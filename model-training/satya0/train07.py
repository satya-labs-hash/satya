"""Two supervised decisions. Train on old training roles and independently generated comparisons."""
from pathlib import Path
from random import Random
import sys,json
import numpy as np
from train04 import parse,make,update
from scope07 import name_features,q_features,prob
from cases01 import digest
from check01 import check,read

TRAIN=["registrar","loan officer","safety examiner","fire inspector","regional director","agency",
       "legal adviser","trustee","carrier","board","official","manager","representative","applicant",
       "claimant","teacher","employee","technician","recipient","company","office","auditor","provider",
       "member","director","commission","agent","organization","surveyor","physician","vendor"]
DEV=["certification panel","examiner","payroll clerk","cooperative","publisher","librarian","arbiter"]
ORG=["Transit Board","Registry Council","Research Division","Village Office","Judicial Assembly","Finance Committee","Appeals Bureau","Training Institute","Licensing Authority"]
OTHER=["Civil Review Panel","Agriculture Ministry","Parliamentary Secretariat"]
# Positive counterfactuals retain the qualification. Negative pairs preserve the noun.
PATTERNS=[
 ("who received a permit from the {org}", "with a permit issued by the {org}", "who never received a permit from the {org}"),
 ("holding a valid {obj} license", "licensed for the {obj}", "without a valid {obj} license"),
 ("who filed the {obj} application", "having filed an application for the {obj}", "who did not file an application for the {obj}"),
 ("participating in the {obj} program", "who participates in the {obj} program", "with no participation in the {obj} program"),
 ("whose {obj} was approved", "with approval for the {obj}", "whose {obj} was denied"),
 ("assigned to the {org}", "with an assignment to the {org}", "never assigned to the {org}"),
 ("covered by section {num}", "within the coverage of section {num}", "outside the coverage of section {num}"),
 ("who reported a {obj} violation", "having reported the violation involving a {obj}", "accused of a {obj} violation who made no report"),
 ("subject to an order of the {org}", "who is subject to the {org} order", "not subject to any {org} order"),
 ("who chose not to renew the {obj}", "who declined renewal of the {obj}", "who elected to keep the {obj}"),
 ("having authority to review the {obj}", "authorized to review the {obj}", "with no authority to review the {obj}"),
 ("eligible for the {obj} payment","who qualifies for payment for the {obj}","who is ineligible for the {obj} payment"),
 ("except those appointed by the {org}","not appointed by the {org}","appointed by the {org}"),
 ("excluding anyone employed by the {org}","who has never been employed by the {org}","employed by the {org}"),
 ("other than a holder of a {obj} permit","without a {obj} permit","who holds a {obj} permit"),
 ("who works in the {org}", "working at the {org}", "who does not work in the {org}"),
 ("who is registered under the {obj} scheme", "registered in the {obj} scheme", "unregistered in the {obj} scheme"),
 ("identified in paragraph {num}", "listed in paragraph {num}", "not listed in paragraph {num}"),
 ("that has entered the {obj} agreement", "that signed the agreement covering the {obj}", "that has not entered the {obj} agreement"),
 ("who sought reimbursement for the {obj}", "seeking reimbursement for a {obj}", "who sought no reimbursement for the {obj}"),
 ("appointed to the {org} with written consent","with a written consent appointment to the {org}","appointed to the {org} without written consent")]
MISSING=[""," whose qualification is unknown"," with no record of eligibility"," whose file is silent",
         " who applied yesterday"," who requested information"," whose status has not been established"]
def generated(valid):
    groups=DEV if valid else TRAIN
    orgs=OTHER if valid else ORG
    objects=["parcel","solar","shelter"] if valid else ["camp","building","credit","pension","waste","garden","theater","rental","education"]
    rng=Random(7344 if valid else 7031)
    for i in range(250 if valid else 1500):
        role,other=rng.sample(groups,2)
        city,elsewhere=rng.sample(orgs,2)
        args=dict(org=city,obj=rng.choice(objects),num=rng.randrange(50,99) if valid else rng.randrange(2,49))
        need,same,opp=[k.format(**args) for k in PATTERNS[i%len(PATTERNS)]]
        title="the "+role; org="the "+city
        h=title+" "+need
        nr="the "+other
        for original,query,match in [
            (h,rng.choice([title,title+" "+same,title+" "+opp]),1),
            (title+" of "+org,org+" "+role,1),
            (title+" of the United States "+city,"the "+city+" federal "+role,1),
            (title+" of the United States "+city,"the "+city+" "+role,1),
            (title,"a "+rng.choice(["local","district","regional","tax","civil","health","project","staff","county"])+" "+role,1),
            (title+" of "+org,nr+" for "+org,0),
            (title+" for "+org,"the "+role+" for the "+elsewhere,0),
            (title+" of "+org,org+"'s "+role,1),
            (title+" of "+org,"the "+role+" of the "+elsewhere,0),
            (title+" or "+nr,nr,1),
            (title+" of the Bureau of "+city+" "+need, "the Bureau of "+city+" "+role+" "+same,1),
            (title+" of "+org,org+" of "+title,0),
            (title+" of "+org+" "+need,org+" "+role+" "+same,1),
            (title+" of "+org+" "+need,nr+" of "+org+" "+same,0),
            (title+", "+nr+", or the "+rng.choice(groups)+" "+need,nr+" "+same,1),
            (h,"a "+rng.choice(["local","district","regional","tax","civil","health","project","staff","county"])+" "+role+" "+same,1),
            (h,nr+" "+same,0),
            (h,nr+rng.choice([" working for "," assigned to "," acting for "," advising "," assisting "," retained by "])+title,0),
            (title+" of "+org, nr+" of "+org,0),
            (h,title+"'s "+other,0),
            (h,"the "+rng.choice(["deputy","assistant","former","vice"])+" "+role,0),
            (h,title,1)]:
            yield "identity",original,query,match
        for query,label in [(title+" "+same,0),(title+" "+opp,1),(title+rng.choice(MISSING),2)]:
            yield "qualification",h,query,label
        if not any(w in need for w in ("except","excluding","other than")):
            yield "qualification",h,h,0
        else:
            yield "qualification",h,title+rng.choice([" whose appointment is unclear"," whose status is unknown"]),2

def dataset(root,valid):
    rows=list(generated(valid))
    path=root/"satya06"/("valid.jsonl" if valid else "train.jsonl")
    for t in parse(path):
        if t["sections"] and t["role"] in ("supported","actor"):
            rows.append(("identity",t["holder"],t["queried"],int(t["role"]=="supported")))
    return list(dict.fromkeys(rows))
def organize(rows,k):
    fn=name_features if k=="identity" else q_features
    group=[(h,a,y) for typ,h,a,y in rows if typ==k]
    return np.array([fn(h,a) for h,a,_ in group]),np.array([y for _,_,y in group])
def fit(train,test):
    models={};info={}
    for k,n in [("identity",2),("qualification",3)]:
        x,y=organize(train,k)
        val,v=organize(test,k)
        rng=np.random.default_rng(7572)
        net=make(x.shape[1],n,rng)
        step=0
        for epoch in range(22):
            perm=rng.permutation(len(y))
            for left in range(0,len(y),96):
                sel=perm[left:left+96];step+=1
                update(net,x[sel],np.eye(n)[y[sel]],step,.003 if epoch<17 else .001)
        models[k]=net[0]
        z=np.array([prob(row,net[0]).argmax() for row in val])
        info[k]=dict(params=sum(w.size for w in net[0]),training=len(y),development=len(v),
                     correct=int((z==v).sum()),confusion=[[int(sum((v==i)&(z==j))) for j in range(n)] for i in range(n)])
    return models,info

def load(root):
    d=root/"satya07";info=read(d/"training.json")
    for k,h in info["files"].items():
        check(digest(d/k)==h,"Training data/weights changed: "+k)
    for k,h in info["code"].items():
        check(digest(Path(__file__).with_name(k))==h,"Code changed: "+k)
    with np.load(d/"relations.npz",allow_pickle=False) as weights:
        return {k:[weights[k+str(i)] for i in range(4)] for k in info["tasks"]}

def main(root,repeat):
    d=root/"satya07";d.mkdir(exist_ok=True)
    train=dataset(root,False);valid=dataset(root,True)
    seen={(k,h.lower(),a.lower()) for k,h,a,y in train}
    valid=[r for r in valid if tuple(s.lower() for s in r[:3]) not in seen]
    print("train/dev",len(train),len(valid),flush=True)
    nets,info=fit(train,valid)
    if repeat:
        old=load(root)
        for k in nets:check(all(np.array_equal(a,b) for a,b in zip(nets[k],old[k],strict=True)),"Training drift")
        print("Identical tensors");return
    check(not (d/"locked.json").exists(),"Cannot overwrite sealed experiment")
    for k,rows in [("train",train),("dev",valid)]:
        (d/(k+".jsonl")).write_text("".join(json.dumps(dict(task=t,holder=h,query=q,target=y))+"\n" for t,h,q,y in rows))
    np.savez(d/"relations.npz",**{k+str(i):w for k,arr in nets.items() for i,w in enumerate(arr)})
    result=dict(tasks=info,files={k:digest(d/k) for k in ["relations.npz","train.jsonl","dev.jsonl"]},
                code={k:digest(Path(__file__).with_name(k)) for k in ["train07.py","scope07.py","train04.py"]})
    (d/"training.json").write_text(json.dumps(result,indent=2))
    print(info)
if __name__=="__main__":main(Path(sys.argv[1]),"--repeat" in sys.argv)
