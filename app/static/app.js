"use strict";
const $ = (tag, className, text, raw=false) => {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = raw ? text : t(text);
  return el;
};
const root = document.getElementById("app");
const account = document.getElementById("account");
const state = {token: sessionStorage.getItem("eclass-token"), user:null, courses:[], course:null, tab:null, quiz:null, page:"dashboard", month:new Date(new Date().getFullYear(),new Date().getMonth(),1)};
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
function logoutLocal(){state.token=null;state.user=null;state.course=null;state.quiz=null;state.page="dashboard";sessionStorage.removeItem("eclass-token");account.replaceChildren();}
function renderAccount(){
  account.replaceChildren();
  if(!state.user)return;
  const name=$("div","account-name"),displayName=localized(state.user,"name");name.dataset.initial=displayName.slice(0,1).toUpperCase();name.append($("strong","",displayName,true),$("small","",roleLabel[state.user.role]));
  account.append(name,btn("Sign out","secondary",async()=>{try{await api("/api/auth/logout","POST");}finally{logoutLocal();renderLogin();}}));
}
function renderLogin(){
  root.replaceChildren();const box=$("section","login"),story=$("section","login-story"),card=$("div","card");
  story.append($("div","eyebrow","Software Engineering Laboratory"),$("h2","","Your learning portal"),$("p","","Access course materials, academic support and your study schedule in one place."));
  const subjects=$("div","login-subjects");
  for(const title of ["Courses","Materials","Announcements","Calendar"])subjects.append($("span","",title));
  story.append(subjects,icon("welcome","login-art"));
  card.append($("div","eyebrow","PPU · Academic workspace"),$("h1","","Welcome back"),$("p","muted","Sign in to access your courses, resources, and learning support."));
  const email=labeled("Email","email"),pw=labeled("Password","password"),status=$("div"),form=$("form");
  const go=$("button","primary","Sign in");go.type="submit";
  form.append(email.wrap,pw.wrap,go,status);
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent=t("Signing in…");
    try{const data=await api("/api/auth/login","POST",{email:email.input.value,password:pw.input.value});state.token=data.token;state.user=data.user;sessionStorage.setItem("eclass-token",data.token);await loadDashboard();}
    catch(err){showError(status,err);}finally{go.disabled=false;go.textContent=t("Sign in");}});
  card.append(form,$("p","login-note","Use your assigned demonstration or course account."));box.append(story,card);root.append(box);
}
async function loadDashboard(){
  renderAccount();state.courses=await api("/api/courses");
  if(state.user.role==="admin"){state.page="admin";renderWorkspace();return;}
  state.course=state.courses.find(c=>c.id===state.course?.id)||state.courses.find(c=>c.code==="SE101")||state.courses[0]||null;
  state.tab=state.user.role==="student"?"Ask assistant":"Materials";
  state.page="dashboard";
  renderWorkspace();
}
function courseTitle(course) {return language()==="ar" && course.title_ar ? course.title_ar : course.title;}
function localized(item, field){return language()==="ar" && item[field+"_ar"] ? item[field+"_ar"] : item[field];}
function courseInstructor(course){
  const profile=course.instructor;
  return profile && localized(profile,"name") ? profile : null;
}
function instructorProfile(course){
  const profile=courseInstructor(course),panel=$("section","card course-instructor-panel");
  const title=$("div","instructor-panel-heading"),mark=$("span","instructor-avatar");mark.append(icon("admin"));
  const name=$("div","instructor-identity");name.append($("span","eyebrow","Course instructor"));
  name.append($("h2","instructor-name",profile?localized(profile,"name"):"Instructor not available",!!profile));
  title.append(mark,name);panel.append(title);
  if(profile){
    const information=$("dl","instructor-details");
    for(const [label,field] of [["Office hours","office_hours"],["Office location","office_location"]]){
      const value=localized(profile,field);
      if(!value&&field==="office_location")continue;
      const row=$("div","instructor-detail");
      row.append($("dt","",label),$("dd","",value||"Office hours not provided.",!!value));
      information.append(row);
    }
    panel.append(information);
    if(profile.is_demo)panel.append($("p","instructor-disclaimer","Demo profile · sample information, not official PPU office hours."));
  }
  return panel;
}
function openCourse(course){state.course=course;state.quiz=null;state.tab=state.user.role==="student"?"Ask assistant":"Materials";state.page="course";renderWorkspace();}
function icon(name,className="nav-symbol"){
  const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");
  svg.setAttribute("class",className);svg.setAttribute("aria-hidden","true");svg.setAttribute("focusable","false");
  const use=document.createElementNS("http://www.w3.org/2000/svg","use");
  use.setAttribute("href","/static/campus-icons.svg#"+name);svg.append(use);return svg;
}
function navigate(page){state.page=page;renderWorkspace();}
function pageNav(){
  const nav=$("nav","global-nav");nav.setAttribute("aria-label",t("Academic workspace"));
  const entries=state.user.role==="admin"?[["admin","Administration","admin"]]:[["dashboard","Overview","overview"],["courses","Courses","courses"]];
  nav.append($("span","nav-section-label","Workspace"));
  for(const [key,label,glyph] of [...entries,["announcements","Announcements","announcements"],["calendar","Calendar","calendar"]]){
    const active=state.page===key || (key==="courses"&&state.page==="course");
    const b=btn("", "nav-link"+(active?" active":""),()=>navigate(key)); b.append(icon(glyph),$("span","",label));if(active)b.setAttribute("aria-current","page");nav.append(b);
  }
  const bottom=$("div","sidebar-note"); bottom.append(icon("courses"),$("strong","","eClass AI"),$("small","","Software Engineering Laboratory"));
  nav.append(bottom);return nav;
}
function renderWorkspace(){
  const shell=$("div","workspace-shell"),pane=$("section","workspace-content");shell.append(pageNav(),pane);root.replaceChildren(shell);
  if(state.page==="announcements"){renderAnnouncements(pane);return;}
  if(state.page==="calendar"){renderCalendar(pane);return;}
  if(state.page==="admin"){renderAdmin(pane);return;}
  if(state.page==="dashboard"){renderOverview(pane);return;}
  if(state.page!=="course"){renderCourseDirectory(pane);return;}
  const layout=$("div","layout"),side=$("aside","sidebar"),sc=$("div","card"),list=$("div","course-list"),main=$("section");
  sc.append($("div","eyebrow","My courses"));
  for(const course of state.courses){
    const b=btn("", "course-btn"+(state.course?.id===course.id?" active":""),()=>openCourse(course));
    b.append($("small","course-code",course.code),$("strong","",courseTitle(course),true));list.append(b);}
  if(!state.courses.length)list.append($("p","muted","No courses assigned."));
  sc.append(list);side.append(sc);layout.append(side,main);pane.append(layout);
  if(!state.course){main.append($("div","card empty","Contact your administrator to access a course."));return;}
  const hero=$("div","hero");hero.append($("div","eyebrow",state.course.code),$("h1","",courseTitle(state.course),true),$("p","muted","Your course-specific academic workspace"));
  main.append(hero);
  if(state.user.role==="student"){
    main.append(instructorProfile(state.course));
    renderStudentGuidance(main,state.course);
  }
  const tabs=$("nav","tabs");
  const names=state.user.role==="student"?["Ask assistant","Practice quiz","Materials"]:["Materials","Guidance","Exam reports"];
  if(!names.includes(state.tab))state.tab=names[0];
  for(const label of names){const b=btn(label,"tab"+(label===state.tab?" active":""),()=>{state.tab=label;renderWorkspace();});if(label===state.tab)b.setAttribute("aria-current","page");tabs.append(b);}
  const content=$("div");main.append(tabs,content);
  if(state.tab==="Ask assistant")renderChat(content);
  if(state.tab==="Practice quiz")renderQuizzes(content);
  if(state.tab==="Materials")renderMaterials(content);
  if(state.tab==="Guidance")renderGuidance(content);
  if(state.tab==="Exam reports")renderReports(content);
}
function pageHeading(title,description){
  const wrap=$("div","page-heading");wrap.append($("h1","",title),$("p","muted",description));return wrap;
}
const courseArt={DB201:["database","0"],DS204:["structures","1"],NET203:["network","2"],SE101:["engineering","3"],WEB202:["web","4"],ARCH301:["structures","3"],QA302:["book","2"]};
function courseCards(parent){
  if(!state.courses.length){parent.append($("div","card empty","No courses assigned."));return;}
  const grid=$("div","course-grid");
  state.courses.forEach((course,i)=>{
    const tile=$("article","course-tile"),art=courseArt[course.code]||["book",String(i%5)];tile.dataset.color=art[1];
    const header=$("div","course-tile-header"),code=$("span","course-code",course.code,true),mark=icon(art[0],"course-illustration");
    header.append(code,mark);
    const body=$("div","course-tile-body"),h=$("h2","",courseTitle(course),true),open=btn("","course-open",()=>openCourse(course));
    open.append($("span","","Open course"),icon("arrow","course-arrow"));
    body.append(h);
    if(state.user.role==="student"){
      const profile=courseInstructor(course),line=$("div","course-instructor-meta");
      line.append(icon("admin"),$("span","course-instructor-name",profile?localized(profile,"name"):"Instructor not available",!!profile));
      if(profile?.is_demo)line.append($("span","course-instructor-demo","Demo"));
      body.append(line);
    }
    body.append(open);tile.append(header,body);
    tile.addEventListener("click",event=>{if(!open.contains(event.target))openCourse(course);});
    grid.append(tile);
  });parent.append(grid);
}
function renderCourseDirectory(parent){
  const title=pageHeading("My courses","Select a course to view its resources and activities.");
  title.append($("span","count",String(state.courses.length)));parent.append(title);courseCards(parent);
}
function metric(label,glyph,count,action){
  const b=btn("","overview-metric",action),circle=$("span","metric-icon"),value=$("strong","metric-number",String(count),true),text=$("span","metric-label",label);
  circle.append(icon(glyph));b.append(circle,$("span","metric-text"));b.lastChild.append(value,text);return {button:b,value};
}
function sectionHeading(title,actionLabel,action){
  const h=$("div","section-heading");h.append($("h2","",title));
  if(action){const b=btn("","text-action",action);b.append($("span","",actionLabel),icon("arrow","course-arrow"));h.append(b);}
  return h;
}
function renderOverview(parent){
  const welcome=$("section","dashboard-welcome"),copy=$("div","welcome-copy"),greet=language()==="ar"?"أهلاً بك، ":"Welcome back, ";
  copy.append($("span","welcome-kicker","Academic workspace"),$("h1","",greet+localized(state.user,"name"),true),$("p","","Your courses, announcements and schedule, all in one place."));
  const date=$("time","welcome-date",displayDate(dateKey(new Date()),{weekday:"long",month:"long",day:"numeric"}),true);
  copy.append(date);welcome.append(copy,icon("welcome","welcome-art"));parent.append(welcome);
  const summary=$("div","overview-metrics"),courses=metric("My courses","courses",state.courses.length,()=>navigate("courses")),notices=metric("Announcements","announcements","—",()=>navigate("announcements")),events=metric("Upcoming events","calendar","—",()=>navigate("calendar"));
  summary.append(courses.button,notices.button,events.button);parent.append(summary);
  const grid=$("div","overview-grid"),left=$("section","overview-courses"),right=$("aside","overview-updates");
  left.append(sectionHeading("My courses","View all",()=>navigate("courses")));courseCards(left);
  const news=$("section","dashboard-panel"),newsList=$("div","dashboard-list"),schedule=$("section","dashboard-panel"),agenda=$("div","dashboard-list");
  news.append(sectionHeading("Recent announcements","View all",()=>navigate("announcements")),newsList);
  schedule.append(sectionHeading("Upcoming events","View calendar",()=>navigate("calendar")),agenda);
  newsList.append($("p","muted","Loading…"));agenda.append($("p","muted","Loading…"));right.append(schedule,news);grid.append(left,right);parent.append(grid);
  api("/api/calendar").then(items=>{
    const upcoming=items.filter(e=>e.date>=dateKey(new Date())).sort((a,b)=>a.date.localeCompare(b.date));events.value.textContent=String(upcoming.length);agenda.replaceChildren();
    if(!upcoming.length){agenda.append($("p","muted","No upcoming events."));return;}
    const preview=upcoming.slice(0,3),holiday=upcoming.find(e=>e.kind==="holiday");
    if(holiday&&!preview.some(e=>e.id===holiday.id))preview.push(holiday);
    for(const e of preview){
      const row=btn("","dashboard-event"+(e.kind==="holiday"?" is-holiday":""),()=>{
        const [year,month]=e.date.split("-").map(Number);state.month=new Date(year,month-1,1);navigate("calendar");
      }),stamp=$("span","date-stamp");
      stamp.append($("strong","",displayDate(e.date,{day:"numeric"}),true),$("small","",displayDate(e.date,{month:"short"}),true));
      const info=$("div","update-info");info.append($("span","update-code",e.kind==="holiday"?t("Holiday"):e.course_code,true),$("strong","",localized(e,"title"),true));row.append(stamp,info);agenda.append(row);
    }
  }).catch(error=>{showError(agenda,error);});
  api("/api/announcements").then(items=>{
    notices.value.textContent=String(items.length);newsList.replaceChildren();
    if(!items.length){newsList.append($("p","muted","No announcements available."));return;}
    for(const n of items.slice(0,3)){
      const row=$("div","dashboard-notice"),symbol=$("span","notice-icon");symbol.append(icon("announcements"));
      const info=$("div","update-info");info.append($("span","update-code",n.course_code,true),$("strong","",localized(n,"title"),true),$("small","muted",displayDate(n.published_at,{month:"short",day:"numeric"}),true));row.append(symbol,info);newsList.append(row);
    }
  }).catch(error=>{showError(newsList,error);});
}
function courseFilter(items){
  const values=[...new Map(items.map(x=>[x.course_id,[x.course_id,localized(x,"course_title")]])).values()];
  return selectField("Course",[["all","All courses"],...values]);
}
function displayDate(date,options={year:"numeric",month:"short",day:"numeric"}){
  const value=String(date||"").slice(0,10);
  const match=/^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
  if(!match)return String(date||"");
  const d=new Date(Number(match[1]),Number(match[2])-1,Number(match[3]));
  return d.toLocaleDateString(language()==="ar"?"ar-PS":"en-GB",options);
}
async function renderAnnouncements(parent){
  parent.append(pageHeading("Course announcements","Updates from your enrolled or assigned courses."));
  const card=$("section","card announcements"),list=$("div","notice-list");
  card.append($("p","muted","Loading…"));parent.append(card);
  try{
    const items=await api("/api/announcements"),filter=courseFilter(items);
    filter.wrap.className="filter";card.replaceChildren(filter.wrap,list);
    const draw=()=>{
      list.replaceChildren();
      const visible=items.filter(n=>filter.input.value==="all"||String(n.course_id)===filter.input.value);
      if(!visible.length){list.append($("p","empty","No announcements available."));return;}
      for(const item of visible){
        const notice=$("article","notice"),meta=$("div","row");
        meta.append($("span","badge",item.course_code),$("time","muted small",displayDate(item.published_at)));
        const title=$("h2","",localized(item,"title"),true),body=$("p","",localized(item,"body"),true);
        body.dir="auto";notice.append(meta,title,body);list.append(notice);
      }
    };
    filter.input.addEventListener("change",draw);draw();
  }catch(error){showError(card,error);}
}
const eventTypes={assignment:"Assignment",quiz:"Quiz",lecture:"Lecture",holiday:"Holiday",other:"Other"};
const dateKey=d=>d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");
async function renderCalendar(parent){
  parent.append(pageHeading("Course calendar","Upcoming activities, quizzes and coursework."));
  const card=$("section","card calendar-card");parent.append(card);card.append($("p","muted","Loading…"));
  try{
    const events=await api("/api/calendar"),filter=courseFilter(events);filter.wrap.className="filter";
    const toolbar=$("div","calendar-toolbar"),title=$("h2"),grid=$("div","calendar-grid"),agenda=$("div","calendar-agenda");
    const prev=btn("‹","secondary calendar-arrow",()=>{state.month=new Date(state.month.getFullYear(),state.month.getMonth()-1,1);draw();});
    const next=btn("›","secondary calendar-arrow",()=>{state.month=new Date(state.month.getFullYear(),state.month.getMonth()+1,1);draw();});
    prev.setAttribute("aria-label",t("Previous month"));next.setAttribute("aria-label",t("Next month"));
    const controls=$("div","row");controls.append(prev,btn("Today","secondary",()=>{const d=new Date();state.month=new Date(d.getFullYear(),d.getMonth(),1);draw();}),next);
    toolbar.append(title,controls);card.replaceChildren(filter.wrap,toolbar,grid,agenda);
    const draw=()=>{
      const month=state.month,year=month.getFullYear(),m=month.getMonth();
      title.textContent=month.toLocaleDateString(language()==="ar"?"ar-PS":"en-GB",{year:"numeric",month:"long"});
      grid.replaceChildren();agenda.replaceChildren();
      const visible=events.filter(e=>filter.input.value==="all"||String(e.course_id)===filter.input.value);
      for(let i=0;i<7;i++){const weekday=new Date(2024,0,7+i).toLocaleDateString(language()==="ar"?"ar-PS":"en-GB",{weekday:"short"});grid.append($("div","calendar-day-label",weekday));}
      for(let i=0;i<month.getDay();i++)grid.append($("div","calendar-cell blank"));
      const num=new Date(year,m+1,0).getDate(),today=dateKey(new Date());
      for(let i=1;i<=num;i++){
        const key=dateKey(new Date(year,m,i)),cell=$("div","calendar-cell"+(key===today?" today":""));
        cell.append($("span","day-number",String(i)));
        for(const e of visible.filter(x=>x.date===key)){
          const mark=$("div","calendar-event "+(eventTypes[e.kind]?e.kind:"other"),localized(e,"title"),true);mark.title=localized(e,"title");cell.append(mark);
        }
        grid.append(cell);
      }
      for(let j=(month.getDay()+num)%7;j>0&&j<7;j++)grid.append($("div","calendar-cell blank"));
      const rows=visible.filter(e=>e.date.startsWith(dateKey(month).slice(0,7))).sort((a,b)=>a.date.localeCompare(b.date));
      if(!rows.length){agenda.append($("p","empty","No events this month."));return;}
      for(const e of rows){
        const item=$("article","agenda-item"),meta=$("div","row"),body=$("div");
        meta.append($("span","badge",e.course_code),$("span","badge event-badge "+(eventTypes[e.kind]?e.kind:"other"),eventTypes[e.kind]||"Other"));
        body.append(meta,$("h3","",localized(e,"title"),true),$("p","muted",localized(e,"description"),true));
        item.append($("time","agenda-date",displayDate(e.date,{month:"short",day:"numeric"})),body);agenda.append(item);
      }
    };
    filter.input.addEventListener("change",draw);draw();
  }catch(error){showError(card,error);}
}
function readableAnswer(text){
  // Present emphasis as text nodes, not arbitrary HTML from an external response.
  const body=$("div","answer"),parts=String(text).split(/(\*\*[^*\n]+\*\*)/g);
  body.dir="auto";
  for(const part of parts){
    if(/^\*\*[^*\n]+\*\*$/.test(part))body.append($("strong","",part.slice(2,-2),true));
    else body.append(document.createTextNode(part));
  }
  return body;
}
function messageCard(m){
  const box=$("article","message"),kind=m.engine==="external-model"?"ai":m.engine==="policy"?"policy":"retrieval";
  const question=$("div","question",m.question,true);question.dir="auto";
  box.append(question,$("span","badge badge--"+kind,m.engine==="external-model"?"AI response":m.engine==="policy"?"Assignment guidance":"Source retrieval"),readableAnswer(m.answer));
  if(m.sources.length)box.append($("div","sources",t("Sources: ")+m.sources.join(" · ")));return box;
}
async function renderChat(parent){
  const card=$("div","card chat-card");heading(card,"Ask your course assistant","Responses use approved course materials. Do not include personal details; requests may be processed by an external AI service. Assignment help is limited to guidance.");
  const history=$("div","history"),form=$("form","chat-form"),mode=selectField("Request type",[["explain","Explain a concept"],["summary","Summarize material"],["assignment","Clarify assignment"]]),q=labeled("Your question","textarea"),status=$("div"),go=$("button","primary","Send request");
  go.type="submit";q.input.placeholder=t("What would you like to understand?");form.append(mode.wrap,q.wrap,go,status);card.append(history,form);parent.append(card);
  const courseId=state.course.id,path="/api/courses/"+courseId+"/messages";
  history.append($("p","muted","Loading conversation…"));
  try{const data=await api(path);history.replaceChildren();if(!data.length)history.append($("p","muted","Start a conversation when you're ready."));else data.forEach(m=>history.append(messageCard(m)));history.scrollTop=history.scrollHeight;}
  catch(e){showError(history,e);}
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent=t("Finding relevant material…");status.replaceChildren();
    try{const m=await api(path,"POST",{mode:mode.input.value,question:q.input.value});if(history.querySelector(".muted"))history.replaceChildren();history.append(messageCard(m));history.scrollTop=history.scrollHeight;q.input.value="";}
    catch(err){showError(status,err);}finally{go.disabled=false;go.textContent=t("Send request");}});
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
async function downloadMaterialPdf(path, materialId, status, button, open=false){
  const viewer=open?window.open("about:blank","_blank"):null;
  if(viewer)viewer.opener=null;
  if(open&&!viewer){showError(status,new Error("Allow pop-ups or download the PDF."));return;}
  button.disabled=true;
  status.replaceChildren();
  try{
    const response=await fetch(path+"/pdf",{headers:{Authorization:"Bearer "+state.token}});
    if(!response.ok){
      if(response.status===401 && state.user){logoutLocal();renderLogin();}
      const error=await response.json().catch(()=>({}));
      throw new Error(error.detail || "Request failed");
    }
    const blob=await response.blob(),url=URL.createObjectURL(blob),link=$("a");
    if(viewer&&!viewer.closed){
      viewer.location.replace(url);
      setTimeout(()=>URL.revokeObjectURL(url),300000);
    }else if(!open){
      link.href=url;link.download="material-"+materialId+".pdf";
      document.body.append(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }else URL.revokeObjectURL(url);
  }catch(error){if(viewer&&!viewer.closed)viewer.close();showError(status,error);}finally{button.disabled=false;}
}
function materialReader(box, path, materialId){
  const reader=$("section","material-reader");
  reader.hidden=true;
  const toggle=btn("Open material","secondary",async()=>{
    if(!reader.hidden){reader.hidden=true;reader.replaceChildren();toggle.textContent=t("Open material");toggle.setAttribute("aria-expanded","false");return;}
    toggle.disabled=true;reader.hidden=false;reader.replaceChildren($("p","muted","Loading…"));
    toggle.setAttribute("aria-expanded","true");toggle.textContent=t("Close material");
    try{
      const detail=await api(path);
      const content=$("div","material-content",detail.content,true);content.dir="auto";
      reader.replaceChildren(content);
      if(detail.has_pdf){
        const actions=$("div","row"),status=$("div"),download=btn("Download original PDF","secondary",()=>downloadMaterialPdf(path,materialId,status,download));
        const open=btn("Open original PDF","secondary",()=>downloadMaterialPdf(path,materialId,status,open,true));
        actions.append(open,download);reader.prepend(actions);reader.append(status);
      }else reader.prepend($("p","muted","Text version"));
    }catch(error){showError(reader,error);}finally{toggle.disabled=false;}
  });
  toggle.setAttribute("aria-expanded","false");
  box.append(reader);
  return toggle;
}
async function renderMaterials(parent){
  const courseId=state.course.id,path="/api/courses/"+courseId+"/materials",card=$("div","card");heading(card,"Course materials",state.user.role==="student"?"Approved resources used by the assistant.":"Manage your course's approved learning sources.");parent.append(card);
  const list=$("div");card.append(list);
  try{
    const materials=await api(path);
    if(!materials.length)list.append($("div","empty","No resources available."));
    for(const m of materials){
      const box=$("article","material"),row=$("div","row between");const name=$("div");name.append($("h3","",m.title,true),$("span","badge"+(m.approved?"":" warn"),t({lecture:"Lecture material",syllabus:"Syllabus",assignment:"Assignment instructions"}[m.kind]||m.kind)+" · "+t(m.approved?"Approved":"Draft")));row.append(name);box.append(row);
      if(state.user.role==="student" || state.user.role==="instructor")row.append(materialReader(box,path+"/"+m.id,m.id));
      if(state.user.role==="instructor"){
        box.append($("p","muted",m.content.slice(0,200)+(m.content.length>200?"…":""),true));
        row.append(btn("Edit","secondary",()=>{parent.replaceChildren();materialForm(parent,m,renderWorkspace);parent.append(btn("Cancel","secondary",renderWorkspace));}),
          btn("Delete","danger",async()=>{if(confirm(t("Delete this resource?"))){try{await api(path+"/"+m.id,"DELETE");renderWorkspace();}catch(e){showError(box,e);}}}));}
      list.append(box);}
    if(state.user.role==="instructor")materialForm(parent,null,renderWorkspace);
  }catch(e){showError(list,e);}
}
function updateCourseCache(course){
  state.courses=state.courses.map(c=>c.id===course.id?course:c);
  if(state.course?.id===course.id)state.course=course;
}
function guidanceText(value){
  const body=$("div","guidance-text",value,true);body.dir="auto";return body;
}
async function renderStudentGuidance(parent,course){
  const panel=$("section","card guidance-panel");parent.append(panel);
  const display=value=>{
    panel.hidden=!value.trim();
    panel.replaceChildren();
    if(value.trim())panel.append($("h2","","Instructions from your instructor"),guidanceText(value));
  };
  display(course.guidance||"");
  try{
    const fresh=await api("/api/courses/"+course.id);
    if(panel.isConnected && state.course?.id===course.id){
      updateCourseCache(fresh);display(fresh.guidance||"");
    }
  }catch(error){if(panel.isConnected){panel.hidden=false;showError(panel,error);}}
}
function renderGuidance(parent){
  const courseId=state.course.id,card=$("div","card guidance-panel"),body=$("div"),status=$("div");
  let saved=state.course.guidance||"";
  status.setAttribute("aria-live","polite");
  heading(card,"Teaching guidance","Set the tone, explanation depth, and learning boundaries for this course.");
  card.append($("p","muted","Saved guidance is visible to enrolled students and used for new AI answers and quizzes."),body,status);
  parent.append(card);
  function renderSaved(){
    const header=$("div","row between");
    header.append($("h3","","Saved guidance"),$("span","badge",saved.trim()?"Saved":"No guidance saved"));
    body.replaceChildren(header);
    if(saved.trim())body.append(guidanceText(saved));
    else body.append($("p","muted","No teaching guidance has been saved yet."));
    body.append(btn(saved.trim()?"Edit guidance":"Add guidance","secondary",renderEditor));
  }
  function renderEditor(){
    status.replaceChildren();
    const form=$("form"),g=labeled("Instructor guidance","textarea",saved,false),submit=$("button","primary","Save guidance");
    g.input.maxLength=3000;submit.type="submit";
    const actions=$("div","row");actions.append(submit,btn("Cancel","secondary",renderSaved));
    form.append(g.wrap,actions);body.replaceChildren(form);
    form.addEventListener("submit",async e=>{
      e.preventDefault();submit.disabled=true;status.replaceChildren();
      try{
        const fresh=await api("/api/courses/"+courseId+"/guidance","PATCH",{guidance:g.input.value});
        updateCourseCache(fresh);saved=fresh.guidance||"";
        if(card.isConnected){renderSaved();showSuccess(status,"Guidance saved.");}
      }catch(err){if(card.isConnected)showError(status,err);}finally{submit.disabled=false;}
    });
  }
  renderSaved();
}
function showQuiz(parent,quiz,readonly=false){
  const card=$("div","card");
  heading(card,quiz.submitted?"Practice result":"Practice quiz");card.append($("p","muted",quiz.topic,true));
  if(quiz.submitted)card.append($("h1","",quiz.score+" / "+quiz.questions.length));
  const form=$("form"),status=$("div");
  quiz.questions.forEach((q,i)=>{
    const group=$("div","quizq");group.append($("h3","",String(i+1)+". "+q.prompt));
    q.options.forEach((op,j)=>{
      const label=$("label","option"+(quiz.submitted&&j===q.correct_index?" correct":quiz.submitted&&j===q.selected_index?" wrong":"")),r=$("input");r.type="radio";r.name="q"+i;r.value=j;r.required=true;r.disabled=quiz.submitted||readonly;if(quiz.submitted)r.checked=q.selected_index===j;label.append(r,document.createTextNode(op));group.append(label);});
    if(quiz.submitted)group.append($("p","muted",t("Explanation: ")+q.explanation),$("p","small muted",t("Source: ")+q.source_title));form.append(group);
  });
  if(!quiz.submitted&&!readonly){const submit=$("button","primary","Submit answers");submit.type="submit";form.append(submit,status);
    form.addEventListener("submit",async e=>{e.preventDefault();const answers=quiz.questions.map((_,i)=>Number(form.querySelector("input[name=q"+i+"]:checked").value));submit.disabled=true;
      try{state.quiz=await api("/api/quizzes/"+quiz.id+"/submit","POST",{answers});parent.replaceChildren();showQuiz(parent,state.quiz);}catch(err){showError(status,err);}finally{submit.disabled=false;}});}
  card.append(form);if(!readonly)card.append(btn("Back to quizzes","secondary",()=>{state.quiz=null;renderWorkspace();}));parent.append(card);
}
async function renderQuizzes(parent){
  if(state.quiz){showQuiz(parent,state.quiz);return;}
  const card=$("div","card"),form=$("form"),topic=labeled("Topic","text"),status=$("div"),go=$("button","primary","Generate practice quiz");
  heading(card,"Practice your course","Choose a topic to generate three different English multiple-choice questions from approved materials.");go.type="submit";topic.input.placeholder=t("e.g. software design patterns");form.append(topic.wrap,go,status);card.append(form);parent.append(card);
  const path="/api/courses/"+state.course.id+"/quizzes";
  form.addEventListener("submit",async e=>{e.preventDefault();go.disabled=true;go.textContent=t("Preparing questions…");try{state.quiz=await api(path,"POST",{topic:topic.input.value});parent.replaceChildren();showQuiz(parent,state.quiz);}catch(err){showError(status,err);}finally{go.disabled=false;go.textContent=t("Generate practice quiz");}});
  const history=$("div","card");heading(history,"Previous quizzes");parent.append(history);
  try{const items=await api(path);if(!items.length)history.append($("p","muted","No quizzes yet."));for(const quiz of items){const row=$("div","material row between");row.append($("strong","",quiz.topic,true),btn(quiz.submitted?t("View result ")+quiz.score+"/"+quiz.questions.length:"Resume","secondary",()=>{state.quiz=quiz;renderWorkspace();}));history.append(row);}}
  catch(e){showError(history,e);}
}
async function renderReports(parent){
  const card=$("div","card");heading(card,"Student exam reports","Only submitted quizzes for this course are displayed.");parent.append(card);
  try{const reports=await api("/api/courses/"+state.course.id+"/reports");if(!reports.length)card.append($("div","empty","No submitted quizzes yet."));for(const report of reports){const row=$("div","material row between");row.append($("strong","",report.student_name+" — "+report.topic),btn(t("View ")+report.score+"/"+report.questions.length,"secondary",()=>{parent.replaceChildren();showQuiz(parent,report,true);parent.append(btn("Back","secondary",renderWorkspace));}));card.append(row);}}
  catch(e){showError(card,e);}
}
function simpleForm(card, title, fields, buttonText, action){
  heading(card,title);const form=$("form"),status=$("div"),submit=$("button","primary",buttonText);submit.type="submit";fields.forEach(f=>form.append(f.wrap));form.append(submit,status);card.append(form);
  form.addEventListener("submit",async e=>{e.preventDefault();submit.disabled=true;try{await action();await loadDashboard();}catch(err){showError(status,err);}finally{submit.disabled=false;}});
}
async function renderAdmin(pane){
  const hero=$("div","hero");hero.append($("div","eyebrow","Administration"),$("h1","","Manage academic access"),$("p","","Create accounts and courses, assign teachers, and enroll students."));pane.append(hero);
  try{
    const users=await api("/api/admin/users"),u=$("div","card"),c=$("div","card"),en=$("div","card"),list=$("div","card");
    const name=labeled("Full name","text"),email=labeled("Email","email"),pw=labeled("Password (10+ characters)","password"),role=selectField("Role",[["student","Student"],["instructor","Instructor"],["admin","Administrator"]]);
    simpleForm(u,"Create account",[name,email,pw,role],"Create account",()=>api("/api/admin/users","POST",{name:name.input.value,email:email.input.value,password:pw.input.value,role:role.input.value}));
    const code=labeled("Course code","text"),title=labeled("Course title","text"),teacher=selectField("Instructor",users.filter(x=>x.role==="instructor").map(x=>[x.id,x.name]));
    simpleForm(c,"Create course",[code,title,teacher],"Create course",()=>api("/api/admin/courses","POST",{code:code.input.value,title:title.input.value,instructor_id:Number(teacher.input.value)}));
    const course=selectField("Course",state.courses.map(x=>[x.id,courseTitle(x)])),student=selectField("Student",users.filter(x=>x.role==="student").map(x=>[x.id,x.name]));
    simpleForm(en,"Enroll student",[course,student],"Enroll student",()=>api("/api/admin/courses/"+course.input.value+"/enrollments","POST",{student_id:Number(student.input.value)}));
    heading(list,"Accounts and courses");
    for(const person of users){const r=$("div","material row between");r.append($("strong","",person.name,true),$("span","badge",roleLabel[person.role]));list.append(r);}
    for(const course of state.courses){const r=$("div","material row between");r.append($("strong","",courseTitle(course),true),$("span","badge",course.code));list.append(r);}
    pane.append(u,c,en,list);
  }catch(e){showError(pane,e);}
}
const themeKey="eclass-theme";
function applyPreferences(){
  const lang=language(),preference=localStorage.getItem(themeKey)||"system";
  document.documentElement.lang=lang;document.documentElement.dir=lang==="ar"?"rtl":"ltr";
  document.documentElement.dataset.theme=preference==="system"?(window.matchMedia("(prefers-color-scheme: dark)").matches?"dark":"light"):preference;
  document.title=t("eClass AI — academic workspace");
  document.getElementById("brand-subtitle").textContent=t("Academic workspace");
  document.getElementById("footer").textContent=t("eClass AI · Software Engineering Laboratory · PPU");
}
function renderPreferences(){
  const prefs=document.getElementById("preferences");prefs.replaceChildren();
  const lang=selectField("Language",[["en","English"],["ar","العربية"]],language());
  const theme=selectField("Theme",[["system","System"],["light","Light"],["dark","Dark"]],localStorage.getItem(themeKey)||"system");
  lang.input.addEventListener("change",()=>{localStorage.setItem("eclass-language",lang.input.value);applyPreferences();renderPreferences();renderAccount();
    if(!state.user)renderLogin();else renderWorkspace();});
  theme.input.addEventListener("change",()=>{localStorage.setItem(themeKey,theme.input.value);applyPreferences();});
  prefs.append(lang.wrap,theme.wrap);
}
async function start(){
  applyPreferences();renderPreferences();
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change",applyPreferences);
  if(state.token){try{state.user=await api("/api/auth/me");await loadDashboard();return;}catch(e){logoutLocal();}}
  renderLogin();
}
start();
