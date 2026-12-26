"use strict";
const $ = (tag, className, text) => {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
};
const root = document.getElementById("app");
const account = document.getElementById("account");
const state = {token: sessionStorage.getItem("eclass-token"), user:null, courses:[], course:null, tab:null, quiz:null};
const roleLabel = {student:"Student",instructor:"Instructor",admin:"Administrator"};
const btn = (text, cls, action) => {
  const b = $("button",cls,text); b.type="button"; b.addEventListener("click",action); return b;
};
const heading = (parent,title,desc) => {parent.append($("h2","",title));if(desc)parent.append($("p","muted",desc));};
const labeled = (label, type, value="", required=true) => {
  const wrap = $("div"); const id = "f-"+Math.random().toString(36).slice(2);
  const lab = $("label","",label);lab.htmlFor=id;
  const input = $(type==="textarea"?"textarea":"input");input.id=id;
  if(type!=="textarea")input.type=type;
  if(type!=="file")input.value=value;
  input.required=required;wrap.append(lab,input);return {wrap,input};
};
function selectField(label, options, val){
  const wrap=$("div"), lab=$("label","",label), input=$("select");
  input.id="s-"+Math.random().toString(36).slice(2);lab.htmlFor=input.id;
  for(const [value,name] of options){const o=$("option","",name);o.value=value;input.append(o);}
  if(val!==undefined)input.value=String(val);
  wrap.append(lab,input);return{wrap,input};
}
function showError(parent,error){parent.replaceChildren($("div","error",error.message||String(error)));}
function showSuccess(parent,msg){parent.replaceChildren($("div","success",msg));}
async function api(path, method="GET", body){
  const headers={};if(state.token)headers.Authorization="Bearer "+state.token;
  if(body!==undefined && !(body instanceof FormData)){headers["Content-Type"]="application/json"; body=JSON.stringify(body);}
  const res=await fetch(path,{method,headers,body});
  if(res.status===204)return null;
  const result=await res.json().catch(()=>({detail:"Unexpected server response"}));
  if(!res.ok){if(res.status===401 && state.user){logoutLocal();renderLogin();}
    const detail=typeof result.detail==="string"?result.detail:Array.isArray(result.detail)?result.detail.map(x=>x.msg).join("; "):"Request failed";
    throw new Error(detail);}
  return result;
}
function logoutLocal(){state.token=null;state.user=null;state.course=null;state.quiz=null;sessionStorage.removeItem("eclass-token");account.replaceChildren();}
function renderAccount(){
  account.replaceChildren();
  if(!state.user)return;
  const name=$("div","account-name");name.dataset.initial=state.user.name.slice(0,1).toUpperCase();name.append($("strong","",state.user.name),$("small","",roleLabel[state.user.role]));
  account.append(name,btn("Sign out","secondary",async()=>{try{await api("/api/auth/logout","POST");}finally{logoutLocal();renderLogin();}}));
}
function renderLogin(){
  root.replaceChildren();const box=$("section","login"),story=$("section","login-story"),card=$("div","card");
  const pitch=$("h2","","Study smarter. ");pitch.append($("span","","Learn with confidence."));
  const points=$("div","login-points");
  for(const [icon,title,detail] of [["✦","Ask & understand","Course-grounded academic support"],["✓","Practice & progress","Quizzes with instant feedback"],["↗","Learn from sources","Approved course materials"]]){
    const item=$("div","login-point"),mark=$("span","point-icon",icon),copy=$("div");mark.setAttribute("aria-hidden","true");
    copy.append($("strong","",title),$("small","",detail));item.append(mark,copy);points.append(item);
  }
  story.append($("div","eyebrow","Learning, reimagined"),pitch,$("p","","A focused academic workspace for your courses, questions and practice."),points);
  card.append($("div","eyebrow","PPU · Academic workspace"),$("h1","","Welcome back"),$("p","muted","Sign in to access your courses, resources, and learning support."));
  const email=labeled("Email","email"),pw=labeled("Password","password"),status=$("div"),form=$("form");
  const go=$("button","primary","Sign in");go.type="submit";
  form.append(email.wrap,pw.wrap,go,status);
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent="Signing in…";
    try{const data=await api("/api/auth/login","POST",{email:email.input.value,password:pw.input.value});state.token=data.token;state.user=data.user;sessionStorage.setItem("eclass-token",data.token);await loadDashboard();}
    catch(err){showError(status,err);}finally{go.disabled=false;go.textContent="Sign in";}});
  card.append(form,$("p","login-note","Use your assigned demonstration or course account."));box.append(story,card);root.append(box);
}
async function loadDashboard(){
  renderAccount();state.courses=await api("/api/courses");
  if(state.user.role==="admin"){renderAdmin();return;}
  state.course=state.courses.find(c=>c.id===state.course?.id)||state.courses[0]||null;
  state.tab=state.user.role==="student"?"Ask assistant":"Materials";
  renderWorkspace();
}
function renderWorkspace(){
  root.replaceChildren();const layout=$("div","layout"),side=$("aside","sidebar"),sc=$("div","card"),list=$("div","course-list"),main=$("section");
  sc.append($("div","eyebrow","My courses"));
  for(const course of state.courses){
    const b=btn("", "course-btn"+(state.course?.id===course.id?" active":""),()=>{state.course=course;state.quiz=null;renderWorkspace();});
    b.dataset.initial=course.code.slice(0,2).toUpperCase();b.append($("strong","",course.title),$("small","",course.code));list.append(b);}
  if(!state.courses.length)list.append($("p","muted","No courses assigned."));
  sc.append(list);side.append(sc);layout.append(side,main);root.append(layout);
  if(!state.course){main.append($("div","card empty","Contact your administrator to access a course."));return;}
  const hero=$("div","hero");hero.append($("div","eyebrow",state.course.code),$("h1","",state.course.title),$("p","","Your course-specific academic workspace"));
  main.append(hero);
  const tabs=$("nav","tabs");
  const names=state.user.role==="student"?["Ask assistant","Practice quiz","Materials"]:["Materials","Guidance","Exam reports"];
  if(!names.includes(state.tab))state.tab=names[0];
  for(const t of names)tabs.append(btn(t,"tab"+(t===state.tab?" active":""),()=>{state.tab=t;renderWorkspace();}));
  const content=$("div");main.append(tabs,content);
  if(state.tab==="Ask assistant")renderChat(content);
  if(state.tab==="Practice quiz")renderQuizzes(content);
  if(state.tab==="Materials")renderMaterials(content);
  if(state.tab==="Guidance")renderGuidance(content);
  if(state.tab==="Exam reports")renderReports(content);
}
function readableAnswer(text){
  // Present emphasis as text nodes, not arbitrary HTML from an external response.
  const body=$("div","answer"),parts=String(text).split(/(\*\*[^*\n]+\*\*)/g);
  for(const part of parts){
    if(/^\*\*[^*\n]+\*\*$/.test(part))body.append($("strong","",part.slice(2,-2)));
    else body.append(document.createTextNode(part));
  }
  return body;
}
function messageCard(m){
  const box=$("article","message"),kind=m.engine==="external-model"?"ai":m.engine==="policy"?"policy":"retrieval";
  box.append($("div","question",m.question),$("span","badge badge--"+kind,m.engine==="external-model"?"AI response":m.engine==="policy"?"Assignment guidance":"Source retrieval"),readableAnswer(m.answer));
  if(m.sources.length)box.append($("div","sources","Sources: "+m.sources.join(" · ")));return box;
}
async function renderChat(parent){
  const card=$("div","card chat-card");heading(card,"Ask your course assistant","Responses use approved course materials. Do not include personal details; requests may be processed by an external AI service. Assignment help is limited to guidance.");
  const history=$("div","history"),form=$("form","chat-form"),mode=selectField("Request type",[["explain","Explain a concept"],["summary","Summarize material"],["assignment","Clarify assignment"]]),q=labeled("Your question","textarea"),status=$("div"),go=$("button","primary","Send request");
  go.type="submit";q.input.placeholder="What would you like to understand?";form.append(mode.wrap,q.wrap,go,status);card.append(history,form);parent.append(card);
  const courseId=state.course.id,path="/api/courses/"+courseId+"/messages";
  history.append($("p","muted","Loading conversation…"));
  try{const data=await api(path);history.replaceChildren();if(!data.length)history.append($("p","muted","Start a conversation when you're ready."));else data.forEach(m=>history.append(messageCard(m)));history.scrollTop=history.scrollHeight;}
  catch(e){showError(history,e);}
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent="Finding relevant material…";status.replaceChildren();
    try{const m=await api(path,"POST",{mode:mode.input.value,question:q.input.value});if(history.querySelector(".muted"))history.replaceChildren();history.append(messageCard(m));history.scrollTop=history.scrollHeight;q.input.value="";}
    catch(err){showError(status,err);}finally{go.disabled=false;go.textContent="Send request";}});
}
function materialForm(parent, item, reload){
  const card=$("div","card"),form=$("form"),title=labeled("Resource title","text",item?.title||""),kind=selectField("Type",[["lecture","Lecture material"],["syllabus","Syllabus"],["assignment","Assignment instructions"]],item?.kind||"lecture"),content=labeled("Source text","textarea",item?.content||"",!!item),approved=selectField("Availability",[["true","Approved for students"],["false","Draft"]],String(item?.approved??true)),file=labeled("Or upload a text-based PDF","file","",false),status=$("div"),submit=$("button","primary",item?"Save changes":"Add material");
  file.input.accept="application/pdf";submit.type="submit";
  heading(card,item?"Edit material":"Add course material");
  form.append(title.wrap,kind.wrap,content.wrap);
  if(!item)form.append(file.wrap);
  form.append(approved.wrap,submit,status);
  card.append(form);parent.append(card);
  const base="/api/courses/"+state.course.id+"/materials";
  form.addEventListener("submit",async e=>{e.preventDefault();submit.disabled=true;
    try{
      if(!item&&file.input.files[0]){
        if(approved.input.value==="false")throw new Error("Upload as approved, then edit availability to draft.");
        const fd=new FormData();fd.append("title",title.input.value);fd.append("kind",kind.input.value);fd.append("file",file.input.files[0]);await api(base+"/pdf","POST",fd);
      }else await api(item?base+"/"+item.id:base,item?"PUT":"POST",{title:title.input.value,kind:kind.input.value,content:content.input.value,approved:approved.input.value==="true"});
      reload();
    }catch(err){showError(status,err);}finally{submit.disabled=false;}});
}
async function renderMaterials(parent){
  const courseId=state.course.id,path="/api/courses/"+courseId+"/materials",card=$("div","card");heading(card,"Course materials",state.user.role==="student"?"Approved resources used by the assistant.":"Manage your course's approved learning sources.");parent.append(card);
  const list=$("div");card.append(list);
  try{
    const materials=await api(path);
    if(!materials.length)list.append($("div","empty","No resources available."));
    for(const m of materials){
      const box=$("article","material"),row=$("div","row between");const name=$("div");name.append($("h3","",m.title),$("span","badge"+(m.approved?"":" warn"),m.kind+" · "+(m.approved?"Approved":"Draft")));row.append(name);box.append(row);
      if(state.user.role==="instructor"){
        box.append($("p","muted",m.content.slice(0,200)+(m.content.length>200?"…":"")));
        row.append(btn("Edit","secondary",()=>{parent.replaceChildren();materialForm(parent,m,renderWorkspace);parent.append(btn("Cancel","secondary",renderWorkspace));}),
          btn("Delete","danger",async()=>{if(confirm("Delete this resource?")){try{await api(path+"/"+m.id,"DELETE");renderWorkspace();}catch(e){showError(box,e);}}}));}
      list.append(box);}
    if(state.user.role==="instructor")materialForm(parent,null,renderWorkspace);
  }catch(e){showError(list,e);}
}
function renderGuidance(parent){
  const card=$("div","card"),form=$("form"),g=labeled("Instructor guidance","textarea",state.course.guidance,false),status=$("div"),submit=$("button","primary","Save guidance");
  submit.type="submit";heading(card,"Teaching guidance","Set the tone, explanation depth, and learning boundaries for this course.");
  form.append(g.wrap,submit,status);card.append(form);parent.append(card);
  form.addEventListener("submit",async e=>{e.preventDefault();submit.disabled=true;try{state.course=await api("/api/courses/"+state.course.id+"/guidance","PATCH",{guidance:g.input.value});state.courses=state.courses.map(c=>c.id===state.course.id?state.course:c);showSuccess(status,"Guidance saved.");}catch(err){showError(status,err);}finally{submit.disabled=false;}});
}
function showQuiz(parent,quiz,readonly=false){
  const card=$("div","card");
  heading(card,quiz.submitted?"Practice result":"Practice quiz",quiz.topic);
  if(quiz.submitted)card.append($("h1","",quiz.score+" / "+quiz.questions.length));
  const form=$("form"),status=$("div");
  quiz.questions.forEach((q,i)=>{
    const group=$("div","quizq");group.append($("h3","",String(i+1)+". "+q.prompt));
    q.options.forEach((op,j)=>{
      const label=$("label","option"+(quiz.submitted&&j===q.correct_index?" correct":quiz.submitted&&j===q.selected_index?" wrong":"")),r=$("input");r.type="radio";r.name="q"+i;r.value=j;r.required=true;r.disabled=quiz.submitted||readonly;if(quiz.submitted)r.checked=q.selected_index===j;label.append(r,document.createTextNode(op));group.append(label);});
    if(quiz.submitted)group.append($("p","muted","Explanation: "+q.explanation),$("p","small muted","Source: "+q.source_title));form.append(group);
  });
  if(!quiz.submitted&&!readonly){const submit=$("button","primary","Submit answers");submit.type="submit";form.append(submit,status);
    form.addEventListener("submit",async e=>{e.preventDefault();const answers=quiz.questions.map((_,i)=>Number(form.querySelector("input[name=q"+i+"]:checked").value));submit.disabled=true;
      try{state.quiz=await api("/api/quizzes/"+quiz.id+"/submit","POST",{answers});parent.replaceChildren();showQuiz(parent,state.quiz);}catch(err){showError(status,err);}finally{submit.disabled=false;}});}
  card.append(form);if(!readonly)card.append(btn("Back to quizzes","secondary",()=>{state.quiz=null;renderWorkspace();}));parent.append(card);
}
async function renderQuizzes(parent){
  if(state.quiz){showQuiz(parent,state.quiz);return;}
  const card=$("div","card"),form=$("form"),topic=labeled("Topic","text"),status=$("div"),go=$("button","primary","Generate practice quiz");
  heading(card,"Practice your course","Choose a topic to generate multiple-choice questions from approved materials.");go.type="submit";topic.input.placeholder="e.g. software design patterns";form.append(topic.wrap,go,status);card.append(form);parent.append(card);
  const path="/api/courses/"+state.course.id+"/quizzes";
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent="Preparing questions…";try{state.quiz=await api(path,"POST",{topic:topic.input.value});parent.replaceChildren();showQuiz(parent,state.quiz);}catch(err){showError(status,err);}finally{go.disabled=false;go.textContent="Generate practice quiz";}});
  const history=$("div","card");heading(history,"Previous quizzes");parent.append(history);
  try{const items=await api(path);if(!items.length)history.append($("p","muted","No quizzes yet."));for(const quiz of items){const row=$("div","material row between");row.append($("strong","",quiz.topic),btn(quiz.submitted?"View result "+quiz.score+"/"+quiz.questions.length:"Resume","secondary",()=>{state.quiz=quiz;renderWorkspace();}));history.append(row);}}
  catch(e){showError(history,e);}
}
async function renderReports(parent){
  const card=$("div","card");heading(card,"Student exam reports","Only submitted quizzes for this course are displayed.");parent.append(card);
  try{const reports=await api("/api/courses/"+state.course.id+"/reports");if(!reports.length)card.append($("div","empty","No submitted quizzes yet."));for(const report of reports){const row=$("div","material row between");row.append($("strong","",report.student_name+" — "+report.topic),btn("View "+report.score+"/"+report.questions.length,"secondary",()=>{parent.replaceChildren();showQuiz(parent,report,true);parent.append(btn("Back","secondary",renderWorkspace));}));card.append(row);}}
  catch(e){showError(card,e);}
}
function simpleForm(card, title, fields, buttonText, action){
  heading(card,title);const form=$("form"),status=$("div"),submit=$("button","primary",buttonText);submit.type="submit";fields.forEach(f=>form.append(f.wrap));form.append(submit,status);card.append(form);
  form.addEventListener("submit",async e=>{e.preventDefault();submit.disabled=true;try{await action();await loadDashboard();}catch(err){showError(status,err);}finally{submit.disabled=false;}});
}
async function renderAdmin(){
  root.replaceChildren();const hero=$("div","hero");hero.append($("div","eyebrow","Administration"),$("h1","","Manage academic access"),$("p","","Create accounts and courses, assign teachers, and enroll students."));root.append(hero);
  try{
    const users=await api("/api/admin/users"),u=$("div","card"),c=$("div","card"),en=$("div","card"),list=$("div","card");
    const name=labeled("Full name","text"),email=labeled("Email","email"),pw=labeled("Password (10+ characters)","password"),role=selectField("Role",[["student","Student"],["instructor","Instructor"],["admin","Administrator"]]);
    simpleForm(u,"Create account",[name,email,pw,role],"Create account",()=>api("/api/admin/users","POST",{name:name.input.value,email:email.input.value,password:pw.input.value,role:role.input.value}));
    const code=labeled("Course code","text"),title=labeled("Course title","text"),teacher=selectField("Instructor",users.filter(x=>x.role==="instructor").map(x=>[x.id,x.name]));
    simpleForm(c,"Create course",[code,title,teacher],"Create course",()=>api("/api/admin/courses","POST",{code:code.input.value,title:title.input.value,instructor_id:Number(teacher.input.value)}));
    const course=selectField("Course",state.courses.map(x=>[x.id,x.title])),student=selectField("Student",users.filter(x=>x.role==="student").map(x=>[x.id,x.name]));
    simpleForm(en,"Enroll student",[course,student],"Enroll student",()=>api("/api/admin/courses/"+course.input.value+"/enrollments","POST",{student_id:Number(student.input.value)}));
    heading(list,"Accounts and courses");
    for(const person of users){const r=$("div","material row between");r.append($("strong","",person.name),$("span","badge",roleLabel[person.role]));list.append(r);}
    for(const course of state.courses){const r=$("div","material row between");r.append($("strong","",course.title),$("span","badge",course.code));list.append(r);}
    root.append(u,c,en,list);
  }catch(e){showError(root,e);}
}
async function start(){
  if(state.token){try{state.user=await api("/api/auth/me");await loadDashboard();return;}catch(e){logoutLocal();}}
  renderLogin();
}
start();
