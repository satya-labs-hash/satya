"""Export question-level paired comparisons, with input order and answer keys checked."""
import csv
from pathlib import Path
import sys
from check01 import read, check

LABEL = {"permitted":"允许","prohibited":"禁止","required":"必须","unknown":"材料不足","tie":"同分"}
NAMES = {
    "unseen":"双主体独立新题","same":"两者权限相同","third":"含第三个主体","missing":"缺少主体",
    "renamed":"上轮更名复测","prior64":"上轮独立题","original160":"上轮训练题抽查",
    "known_names":"熟悉名称","new_names":"新造名称","shared_name":"共同后缀",
    "extra_text":"多一句无关文字","repeated_names":"名称各多出现一次","distractor":"重复无关词",
    "original":"原名","split":"拆开名称","adjacent":"拆开前一词","high":"法条中高频名称",
    "low":"法条中低频名称","multi":"多词元名称","familiar":"换成熟悉名称",
    "first":"只换第一个","second":"只换第二个","swapped":"交换两者名称",
    "wording":"60 对综合旧题","independent":"72 对综合旧题","earlier":"640 对模拟旧题",
    "statutes":"法典原句",
}


def export(folder):
    modes = ("old","raw","match","repeat")
    summary = read(folder/"match/scores.json")["tests"]
    check(set(summary)==set(NAMES),"Unexpected test collection")
    count = 0
    with (folder/"逐题对照.tsv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.writer(stream,delimiter="\t")
        writer.writerow(["试卷","组号","组内题号","原题编号","原始英文输入","标准答案","上一版",
                         "只加训练材料","单次标记","多次标记","修正短追问后","最终标记的词元数","最终整组全对"])
        sealed={"new_ordinary":"最终独立题·常规","new_repeat":"最终独立题·名称重复","new_absent":"最终独立题·未列明主体"}
        for key,title in {**sealed,**NAMES}.items():
            copies = [read(folder/k/(key+".json")) for k in modes]
            extra=folder/"context"/(key+".json")
            copies.append(read(extra) if extra.is_file() else copies[-1])
            size = 4 if "groups_4" in summary.get(key,{}) else (1 if key=="statutes" else 2)
            for i,rows in enumerate(zip(*copies,strict=True)):
                one = rows[0]
                check(all((r["question"],r["label"],r["id"])==(one["question"],one["label"],one["id"])
                          for r in rows),"Score rows misaligned")
                start = i//size*size
                correct = all(r["label"]==r["prediction"] for r in copies[4][start:start+size])
                text = one["question"].replace("\n"," ").replace("\t"," ")
                if text.lstrip().startswith(("=","+","-","@")):
                    text = "'"+text
                writer.writerow([title,i//size+1,1+i%size,one["id"],text,LABEL[one["label"]],
                                 *(LABEL[r["prediction"]] for r in rows),rows[4]["flagged_tokens"],
                                 "是" if correct else "否"])
                count+=1
        for key,title in [("indirect","短追问独立题"),("explicit","直接点名独立题")]:
            original=read(folder/"context"/(key+"-before.json"))
            final=read(folder/"context"/(key+".json"))
            for i,(old,new) in enumerate(zip(original,final,strict=True)):
                correct=all(r["label"]==r["prediction"] for r in final[i//2*2:i//2*2+2])
                writer.writerow([title,i//2+1,i%2+1,new["id"],new["question"],LABEL[new["label"]],
                                 "未测","未测","未测",LABEL[old["prediction"]],LABEL[new["prediction"]],
                                 new["flagged_tokens"],"是" if correct else "否"])
                count+=1
    print("Questions exported:",count)


if __name__=="__main__":
    export(Path(sys.argv[1])/"satya02-eval")
