from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
p=Path(__file__).parent
FONT="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(s,b=False): return ImageFont.truetype(BOLD if b else FONT,s)
ink="#183c49"; light="#e6f3ef"; line="#4f7778"
def use_case():
    im=Image.new("RGB",(1800,1250),"white"); d=ImageDraw.Draw(im)
    d.rounded_rectangle((340,55,1450,1190),radius=20,outline=ink,width=4)
    d.text((895,85),"eClass AI Lab system boundary",font=font(35,True),anchor="mm",fill=ink)
    def actor(x,y,name):
        d.ellipse((x-24,y-65,x+24,y-17),outline=ink,width=5)
        d.line((x,y-17,x,y+68),fill=ink,width=5)
        d.line((x-48,y+9,x+48,y+9),fill=ink,width=5)
        d.line((x,y+68,x-34,y+117),fill=ink,width=5)
        d.line((x,y+68,x+34,y+117),fill=ink,width=5)
        d.text((x,y+148),name,font=font(26,True),anchor="mm",fill=ink)
    actor(170,310,"Student");actor(170,865,"Instructor");actor(1610,820,"Administrator")
    d.rounded_rectangle((1495,245,1745,395),radius=14,fill="#fff3da",outline=line,width=3)
    d.multiline_text((1620,320),"«external»\nGemini API",font=font(26),fill=ink,anchor="mm",align="center")
    cases=[(640,180,"Sign in / sign out"),(640,300,"Open course / resources"),(640,420,"Ask / summarize / clarify"),(640,540,"View own chat history"),(640,660,"Generate / submit quiz"),(640,800,"Manage materials"),(640,920,"Set instructor guidance"),(640,1040,"View quiz reports"),(1130,860,"Create accounts / courses"),(1130,990,"Enroll student")]
    # associations drawn before ovals
    for idx in range(5):d.line((218,319,cases[idx][0]-230,cases[idx][1]),fill=line,width=3)
    for idx in [0,5,6,7]:d.line((218,874,cases[idx][0]-230,cases[idx][1]),fill=line,width=3)
    for idx in [8,9]:d.line((1562,829,cases[idx][0]+230,cases[idx][1]),fill=line,width=3)
    d.line([(1562,829),(1420,730),(1420,180),(870,180)],fill=line,width=3)
    d.line((1495,320,870,420),fill=line,width=3)
    d.line((1495,345,870,660),fill=line,width=3)
    for x,y,t in cases:
        d.ellipse((x-230,y-48,x+230,y+48),fill=light,outline=line,width=3)
        d.text((x,y),t,font=font(24),anchor="mm",fill=ink)
    im.save(p/"use-case.png")
def sequence(file,title,participants,events):
    im=Image.new("RGB",(1650,1000),"white"); d=ImageDraw.Draw(im)
    d.text((825,45),title,font=font(38,True),anchor="mm",fill=ink)
    xs=[150+i*1350/(len(participants)-1) for i in range(len(participants))]
    for x,name in zip(xs,participants):
        d.rounded_rectangle((x-125,100,x+125,190),radius=12,fill=light,outline=line,width=3)
        d.text((x,145),name,font=font(25,True),anchor="mm",fill=ink)
        for y in range(190,965,24):d.line((x,y,x,y+12),fill="#93a9ad",width=3)
    for i,(a,b,label) in enumerate(events):
        y=245+i*100
        xa,xb=xs[a],xs[b]; d.line((xa,y,xb,y),fill=ink,width=3)
        sign=1 if xb>xa else -1
        d.polygon([(xb,y),(xb-16*sign,y-8),(xb-16*sign,y+8)],fill=ink)
        d.text(((xa+xb)/2,y-11),label,font=font(23),anchor="ms",fill=ink)
    im.save(p/file)
use_case()
sequence("sequence-chat.png","Course question sequence",["Student UI","FastAPI","Repository","GeminiAdapter"],[(0,1,"POST /messages + token"),(1,2,"Check course; load approved sources"),(2,1,"Relevant material records"),(1,3,"Generate from selected excerpts"),(3,1,"Response or failure"),(1,2,"Persist Message"),(1,0,"201: answer, source titles, engine")])
sequence("sequence-quiz.png","Quiz submission sequence",["Student UI","FastAPI","Quiz service","Database"],[(0,1,"POST /quizzes/{id}/submit"),(1,3,"Check owner; load questions"),(3,1,"Question records"),(1,2,"Validate answers; compute score"),(2,1,"Score or validation error"),(1,3,"Save selections and score"),(1,0,"200: score and feedback")])
