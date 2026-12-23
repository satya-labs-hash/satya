"""Small closed-world proofs for identity, named items and conditions, with evidence indices."""
import re
from roles06 import keys,terms,frame,norm,inspect
from context06 import certain,concepts,has,agreed
from second05 import output
from corpus05 import U,B,D,P
from language05 import factneg,UNSURE

def role(s):
    return set(keys(s))-{"appoint","designat","concern","duly","nam","select"}
def identity(c,pairs):
    if not c["facts"]:return
    # Only an affirmative assignment can introduce a name, never an application or an interview.
    proofs=[]
    for t,z in pairs:
        who=z["actor"]
        if not who or not z["holder"] or not who[0].isupper() or z["actor_same"]:continue
        if not (t["mode"]=="none" and z["verb"] and z["overlap"]>.82 and t["force"]!=U and t["confidence"]>.88):continue
        if has(r"\b(?:except|unless|only|other than|if|before|when|after|until|during|provided)\b",t["main"]):continue
        for i,s in c["facts"]:
            if not certain(s) or factneg(s):continue
            pat=re.escape(who)
            hit=re.search(r"(?:^"+pat+r"\s+(?:is|was|serves as|has become)\s+|\b(?:appointed|designated|named|elected|selected) "+pat+r"\s+(?:as |to be )?)([^.,;]+)",s,re.I)
            if hit and role(hit[1]) and role(hit[1])==role(z["holder"]):
                proofs.append(agreed(t,[i],"assigned_identity"))
    if len(proofs)==1:return proofs[0]

def property_match(c,pairs):
    # An object ID in the question must be the same subject as the one bearing the property.
    if len(pairs)<2:return
    candidates=[]
    for t,z in pairs:
        m=re.search(r"\b(?:with|bearing|having|carrying)\s+(?:an? |the )?([\w-]+\s+[\w-]+)[.]?$",t["main"],re.I)
        if not m or not z["verb"] or not z["actor_same"] or t["mode"]!="none":return
        obj=set(keys(z["action"])[1:])
        if len(obj)<2:return
        for i,f in c["facts"]:
            sides=re.split(r"\b(?:has|holds|bears|carries|shows|is marked with)\b",f,1,flags=re.I)
            if len(sides)!=2 or set(keys(sides[0]))!=obj or not certain(f) or factneg(f):continue
            if keys(m[1])==keys(sides[1]):candidates.append(agreed(t,[i],"item_and_attribute"))
    if len(candidates)==1:return candidates[0]
    if len(candidates)>1:return output(U,"incompatible_properties")

def location(c,pairs):
    if len(pairs)!=2 or not c["facts"]:return
    for j,(t,z) in enumerate(pairs):
        m=re.search(r"\bexcept\s+((?:in |on |at |inside |within )?[^.,;]+)$",t["main"],re.I)
        if not m or not z["verb"] or z["overlap"]<.8:continue
        other,w=pairs[1-j]
        if not (other["main"].lower().startswith(m[1].lower()+" ") or other["main"].lower().startswith(m[1].lower()+",")):continue
        if other["force"]==U or not concepts(z["action"])<=concepts(other["main"]):continue
        if not (concepts(z["actor"])&concepts(other["main"])):continue
        area=re.sub(r'^(?:in |on |at |inside |within )','',m[1],flags=re.I)
        # A mention of the place alone establishes nothing about who is there.
        hits=[]
        for i,f in c["facts"]:
            loc=re.fullmatch(r"(?:this(?: (?:location|place|spot|area|room|site|venue))?|here|the (?:location|place|area|site)|we|they|the [\w -]+)\s+(?:is|are)\s+(not |outside )?(?:(?:in|on|at|inside|within) )?([^.?]+)[.]?",f,re.I)
            if loc and certain(f) and keys(loc[2])==keys(area):
                if f.lower().startswith("the ") and not has(r"^the (?:location|place|area|site) ",f) and not concepts(z["actor"])&concepts(f):continue
                hits.append((i,bool(loc[1])))
        if len(hits)==1:return agreed(t if hits[0][1] else other,[hits[0][0]],"location_confirmed")
        return output(U,"current_location_unproven")

def joint(t,z,facts):
    cond=t["cond"]
    if t["mode"]!="if" or not z["actor_same"] or not z["verb"] or t["force"]==U:return
    if not facts or has(r'\b(?:or|unless|no|not|except|before|after|more|less)\b',cond):return
    if has(r"^both\b",cond) and not has(r'\band\b',cond):
        words=keys(cond)
        if len(words)<2:return
        group=words[0]
        pred=concepts(cond)-{group}
        for i,f in facts:
            pair=re.fullmatch(r"(?:the )?(?:only |two |only two )(.+?) (?:are|were) (.+?) and (.+?)[.]?",f,re.I)
            if not pair or group not in keys(pair[1]) or not pred:continue
            entities=[set(keys(x)) for x in (pair[2],pair[3])]
            if not all(entities) or entities[0]==entities[1]:continue
            seen={};prev=-99
            for j,s in facts:
                if i==j:continue
                for k,e in enumerate(entities):
                    if not e<=set(keys(s)):continue
                    if factneg(s) or not certain(s):return output(U,"unresolved_member")
                    if concepts(s)==e|pred or (j==prev+1 and has(r"^so (?:is|does|are|did)\b",s) and concepts(s)-{"so"}==e):
                        seen[k]=j
                        prev=j
            if len(set(seen.values()))==2:return agreed(t,[i,*seen.values()],"named_members")
        return
    if not has(r"\band\b",cond):return
    parts=re.split(r"\band\b",cond,flags=re.I)
    if len(parts)!=2 or min(len(concepts(x)) for x in parts)<2:return
    needs=[concepts(p) for p in parts]
    obj=set(keys(z["action"])[1:])
    bound=has(r"^it (?:has|is|was)\b",cond) and len(obj)>=2
    if bound:
        needs=[n|obj for n in needs]
        needs[1]|=set(keys(cond)[1:3])-{"both","has"}
    elif z["overlap"]<.86:return
    refs=[]
    for need in needs:
        hits=[(i,f) for i,f in facts if need<=concepts(f)]
        if not hits or any(factneg(s) or not certain(s) for _,s in hits):return
        refs.append(hits[0][0])
    if len(set(refs))>1:return agreed(t,refs,"all_conditions_established")

def special_conditions(t,z,facts):
    if len(facts)!=1 or t["force"]==U:return
    i,f=facts[0]
    cond=t["cond"]
    if not certain(f):return
    if t["mode"]=="unless" and z["actor_same"] and has(r"\bwritten\b",cond):
        # Explicitly absent permission or an exclusively oral grant cannot supply a writing.
        auth=r"\b(?:consent|approval|permission|authorization|authorisation)\b"
        kind=re.search(auth,cond,re.I)
        if not kind or not has(r'\b(?:no|only oral|only verbal|no written)\s+'+kind[0]+r'\b',f):return
        if has(r'\b(?:but|except|although|previously)\b',f):return
        common=concepts(cond)-concepts("written gives grants provides issues")
        if common<=concepts(f) and len(common)>=2 and z["overlap"]>=.65:
            return agreed(t,[i],"required_form_absent")
    if t["mode"]=="if" and z["verb"] and z["overlap"]>.65:
        exception=re.search(r"\bexcept for ([^,.]+)",t["main"],re.I)
        if exception and concepts(exception[1])<=concepts(f) and not has(r"\b(?:not|other than|outside)\b",f):
            return output(U,"express_exclusion")
