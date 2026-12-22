var Ei=Object.defineProperty;var Ti=Object.getOwnPropertyDescriptor;var h=(n,r,e,t)=>{for(var i=t>1?void 0:t?Ti(r,e):r,a=n.length-1,o;a>=0;a--)(o=n[a])&&(i=(t?o(r,e,i):o(i))||i);return t&&i&&Ei(r,e,i),i};function Mt(n,r,e){let t=document.createElement(n);return t.className=r,e!==void 0&&(t.textContent=e),t}var le=class n extends Event{constructor(e,t){super(n.TYPE,{bubbles:!0,composed:!0});this.errorMessage=e;this.details=t}static{this.TYPE="viewer-error"}};var yn="/api/events",xn="/api/mutate",wn="/api/notify",Sn="/api/upload-artifact-file";function ce(n,r){let e=window.sidecar;if(typeof e?.fetch=="function")return e.fetch(n,r);if(typeof n=="string"||n instanceof URL){let t=new URL(n,window.location.href);if(t.origin===window.location.origin){let i=new URLSearchParams(window.location.search).get("token");return i&&t.searchParams.set("token",i),fetch(t.toString(),r)}}return fetch(n,r)}function Ci(n){return new Promise((r,e)=>{let t=new FileReader;t.onload=()=>{r(t.result)},t.onerror=()=>{e(new Error("Failed to read file as data URL"))},t.readAsDataURL(n)})}async function It(n){let r=n.content;if(!r&&n.file&&(r=await Ci(n.file)),!r)throw new Error("Missing file content");let e={conversation_id:n.conversation_id,filename:n.filename,content:r};n.mime_type&&(e.mime_type=n.mime_type);let t=await ce(`.${Sn}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});if(!t.ok){let i=await t.json().catch(()=>null);throw new Error(i?.error||`Upload failed: HTTP ${t.status}`)}return t.json()}import{css as U,html as A,LitElement as O,nothing as _,render as Ri}from"lit";import{customElement as Mi,property as Ge}from"lit/decorators";var Pt="agys-dismiss",X=class extends O{constructor(){super(...arguments);this.message="";this.details="";this.dismissible=!1;this.tone="error"}connectedCallback(){super.connectedCallback(),this.syncEmpty()}willUpdate(){this.syncEmpty()}updated(){this.syncActionTone()}syncEmpty(){this.toggleAttribute("empty",!this.message)}syncActionTone(){let e=this.shadowRoot?.querySelector('slot[name="action"]');if(!e)return;let t=this.tone==="warning"?"warn":"danger";for(let i of e.assignedElements({flatten:!0})){let a=i.localName==="agys-button"?[i]:i.querySelectorAll("agys-button");for(let o of a)o.getAttribute("variant")!==t&&o.setAttribute("variant",t)}}onDismiss(){this.dispatchEvent(new CustomEvent(Pt,{bubbles:!0,composed:!0}))}render(){let e=this.tone==="warning"?"status":"alert";return A`<div class="alert" role=${e} part="alert">${this.renderContent()}</div>`}renderContent(){return this.message?A`
      <div class="body">
        <div class="message">${this.message}</div>
        ${this.renderDetails()}
      </div>
      <slot name="action" @slotchange=${this.syncActionTone}></slot>
      ${this.renderDismiss()}
    `:_}renderDetails(){return this.details?A`<div class="details">${this.details}</div>`:_}renderDismiss(){return this.dismissible?A`<button type="button" class="dismiss" @click=${this.onDismiss}>Dismiss</button>`:_}};X.styles=U`
    :host {
      display: block;
    }

    /* Visually hidden while empty, but kept in the accessibility tree: never
       display: none, so a new message is announced reliably. */
    :host([empty]) {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }

    .alert {
      display: flex;
      align-items: center;
      gap: var(--agys-space-2);
      padding: var(--agys-space-2) var(--agys-space-3);
      border-radius: var(--agys-radius-sm);
      background: var(--agys-bad-soft);
      color: var(--agys-bad-ink);
      font-family: var(--agys-font);
      font-size: 12px;
      line-height: 1.5;
    }

    :host([tone='warning']) .alert {
      background: var(--agys-warn-soft);
      color: var(--agys-warn-ink);
    }

    .body {
      flex: 1 1 auto;
      min-width: 0;
      overflow-wrap: anywhere;
    }

    .details {
      margin-top: var(--agys-space-1);
      font-family: var(--agys-font-mono);
      white-space: pre-wrap;
    }

    ::slotted([slot='action']) {
      flex: none;
    }

    .dismiss {
      flex: none;
      height: var(--agys-control-h);
      padding: 0 var(--agys-space-3);
      border: none;
      border-radius: var(--agys-radius-sm);
      background: var(--agys-control);
      color: var(--agys-bad-ink);
      font: inherit;
      font-weight: 500;
      cursor: pointer;
    }

    .dismiss:hover {
      background: var(--agys-bad-hover);
    }

    .dismiss:active {
      background: var(--agys-bad-pressed);
    }

    :host([tone='warning']) .dismiss {
      color: var(--agys-warn-ink);
    }

    :host([tone='warning']) .dismiss:hover {
      background: var(--agys-warn-hover);
    }

    :host([tone='warning']) .dismiss:active {
      background: var(--agys-warn-pressed);
    }

    .dismiss:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
  `,h([Ge({type:String})],X.prototype,"message",2),h([Ge({type:String})],X.prototype,"details",2),h([Ge({type:Boolean})],X.prototype,"dismissible",2),h([Ge({type:String,reflect:!0})],X.prototype,"tone",2),X=h([Mi("agys-alert")],X);var kn=1e3,Ii=3e4,At=window.location.href;function En(n){return typeof n=="object"&&n!==null&&!Array.isArray(n)}function Pi(n){return En(n)?En(n.state):!1}function Tn(n,r){let e=null,t=!1;function i(s,c){let d=new URL(s,At);for(let[p,m]of Object.entries(c))d.searchParams.set(p,m);let u=r?.();return u&&d.searchParams.set("conversationId",u),d.href}async function a(){if(!t){t=!0;try{for(;e!=null;){let s=e;e=null;try{await n(s)}catch(c){console.error("[Sidecar UI] Error applying state update:",c)}}}finally{t=!1}}}let o=kn;function l(){let s=new URLSearchParams(window.location.search).get("token"),c=new EventSource(i(`.${yn}`,s?{token:s}:{})),d=!1;c.onopen=()=>{o=kn},c.onmessage=u=>{let p;try{p=JSON.parse(u.data)}catch(m){console.error("[Sidecar UI] Error parsing SSE state event:",m);return}Pi(p)&&(e={...p.state},a())},c.onerror=()=>{!d&&c.readyState===EventSource.CLOSED&&(d=!0,c.close(),console.warn(`[Sidecar UI] SSE connection lost, retrying in ${o}ms`),setTimeout(()=>{o=Math.min(o*2,Ii),l()},o))}}l()}async function Cn(n){let r=await ce(new URL(`.${xn}`,At).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(n)});if(r&&!r.ok)throw new Error(`Failed to post state: HTTP ${r.status}`)}async function Rn(n,r){let e=r?{message:n,conversationId:r}:{message:n},t=await ce(new URL(`.${wn}`,At).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});if(t&&!t.ok)throw new Error(`Failed to notify agent: HTTP ${t.status}`)}var Ai=.4;function $i(n){let r=e=>{let t=e/255;return t<=.03928?t/12.92:((t+.055)/1.055)**2.4};return .2126*r(n.r)+.7152*r(n.g)+.0722*r(n.b)}function Qe(){if(typeof document<"u"){let n=document.documentElement,r=In(getComputedStyle(n).getPropertyValue("--background"));if(r)return $i(r)<Ai;if(n.classList.contains("dark")||n.getAttribute("data-theme")==="dark")return!0;if(n.classList.contains("light")||n.getAttribute("data-theme")==="light")return!1}return typeof window<"u"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}function In(n){if(!n)return null;let r=n.trim(),e=r.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(e)return{r:+`0x${e[1]}`,g:+`0x${e[2]}`,b:+`0x${e[3]}`,a:Math.round(+`0x${e[4]}`/255*100)/100};let t=r.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(t)return{r:+`0x${t[1]}`,g:+`0x${t[2]}`,b:+`0x${t[3]}`};let i=r.match(/^#?([a-f\d])([a-f\d])([a-f\d])([a-f\d])$/i);if(i)return{r:+`0x${i[1]}${i[1]}`,g:+`0x${i[2]}${i[2]}`,b:+`0x${i[3]}${i[3]}`,a:Math.round(+`0x${i[4]}${i[4]}`/255*100)/100};let a=r.match(/^#?([a-f\d])([a-f\d])([a-f\d])$/i);if(a)return{r:+`0x${a[1]}${a[1]}`,g:+`0x${a[2]}${a[2]}`,b:+`0x${a[3]}${a[3]}`};let o=r.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+(?:\.\d+)?|\.\d+))?\s*\)$/i);if(o){let l={r:Number(o[1]),g:Number(o[2]),b:Number(o[3])};return o[4]!==void 0&&(l.a=Number(o[4])),l}return Li(r)}function Li(n){if(typeof document>"u"||typeof CSS>"u"||!CSS.supports("color",n))return null;let r=document.createElement("canvas");r.width=1,r.height=1;let e=r.getContext("2d",{willReadFrequently:!0});if(!e)return null;e.fillStyle=n,e.fillRect(0,0,1,1);let[t,i,a,o]=e.getImageData(0,0,1,1).data;return{r:t,g:i,b:a,a:o/255}}function Mn(n){n.toggleAttribute("data-follow-host",!0),n.dataset.theme=Qe()?"dark":"light"}var Ni={r:16,g:16,b:16},Di={r:250,g:250,b:250};function $t(n=Ni,r=Di){if(typeof document<"u"){let e=getComputedStyle(document.documentElement),t=e.getPropertyValue("--background").trim()||e.getPropertyValue("--canvas-bg").trim()||e.getPropertyValue("--card").trim();if(t){let i=In(t);if(i)return i}}return Qe()?n:r}function _i(n){let r=null,e=null,t=null,i=null,a=()=>{i===null&&(typeof requestAnimationFrame<"u"?i=requestAnimationFrame(()=>{i=null,n(Qe(),$t())}):n(Qe(),$t()))};return typeof window<"u"&&window.matchMedia&&(r=window.matchMedia("(prefers-color-scheme: dark)"),e=()=>a(),r.addEventListener("change",e)),typeof MutationObserver<"u"&&typeof document<"u"&&(t=new MutationObserver(()=>a()),t.observe(document.documentElement,{attributes:!0,attributeFilter:["class","data-theme","style"]})),()=>{i!==null&&typeof cancelAnimationFrame<"u"&&(cancelAnimationFrame(i),i=null),r&&e&&(r.removeEventListener("change",e),r=null,e=null),t&&(t.disconnect(),t=null)}}function Lt(n,r){return Mn(n),_i(()=>{Mn(n),r?.()})}function Nt(n,r={}){let{canvasId:e="canvas",overlayId:t="ui-overlay",logPrefix:i="Sidecar"}=r,a=document.getElementById(e);if(!a)throw new Error(`Missing canvas container element (#${e}) in ui.html`);let o=a,l=o.querySelector(".canvas-placeholder"),s=Mt("div","viewer-host");o.appendChild(s);let c=document.getElementById(t);if(!c)throw new Error(`Missing overlay container element (#${t}) in ui.html`);let d=c,u=document.createElement("agys-alert");u.dismissible=!0,d.replaceChildren(u);function p(x,E=""){u.message=x,u.details=E}function m(){u.message="",u.details=""}u.addEventListener(Pt,m),o.addEventListener(le.TYPE,x=>{x instanceof le&&x.errorMessage&&p(x.errorMessage,x.details)});function f(x){return JSON.stringify(Object.keys(x).sort().map(E=>[E,x[E]]))}let g=null,v=null,b=null,y=window.location.href;async function S(x){let E=C.getConversationId(),ge=E&&x.conversationId==null?{...x,conversationId:E}:x;await Cn(ge)}function k(x){Rn(x,C.getConversationId()||void 0).catch(E=>{console.warn(`[${i}] Failed to notify agent:`,E)})}let C={getConversationId:()=>{let x=window.sidecar&&window.sidecar.conversationId||"";if(x)return x;let E=new URLSearchParams(window.location.search);return E.get("conversationId")||E.get("convId")||""},baseUrl:y,postState:S,notify:k};function N(){if(g)return Promise.resolve(g);if(v)return v;s.replaceChildren(),b=null;let x=n.factory(C);return v=x.init(s).then(()=>(g=x,x),E=>{let ge=E instanceof Error?E.message:String(E);return console.error(`[${i}] Viewer init failed:`,E),p("Viewer initialisation failed",ge),k(`${i}: viewer initialisation failed: ${ge}`),null}).finally(()=>{v=null,l?.remove()}),v}async function ki(x){let E=await N();if(!E)return;let ge=E.getStateKey?.(x)??f(x);if(ge===b)return;m();let We;try{We=await E.reconcile(x,C)}catch(Se){let vn=Se instanceof Error?Se.message:String(Se);console.error(`[${i}] Reconciliation error:`,Se),p(vn,Se instanceof Error?Se.stack:void 0),We={status:"failed",message:vn}}We.status==="rendered"?b=ge:(b=null,k(`${i}: ${We.message}`))}Lt(document.body,()=>{try{g?.themeChanged?.()}catch(x){console.error(`[${i}] Viewer themeChanged failed:`,x)}}),window.__sidecarReady=!0,N(),Tn(ki,C.getConversationId),console.log(`[${i}] Viewer runner initialised.`)}import{css as hs,html as Ve,LitElement as fs}from"lit";import{customElement as ms,state as qe}from"lit/decorators.js";import{choose as gs}from"lit/directives/choose.js";import{ContextProvider as $n}from"@lit/context";import{createContext as An}from"@lit/context";var be=(i=>(i.MAJOR_INCONSISTENCY="MAJOR_INCONSISTENCY",i.MINOR_INCONSISTENCY="MINOR_INCONSISTENCY",i.CORRECT="CORRECT",i.SKIPPED="SKIPPED",i))(be||{});var j=(e=>(e.BIBLIOGRAPHY="BIBLIOGRAPHY",e.CLAIMS="CLAIMS",e))(j||{});var Dt={activeTab:"BIBLIOGRAPHY",bibliographyMap:new Map,claims:[],searchQuery:"",referenceFilter:"all",claimFilter:"all",hideReviewed:!1,reviewed:{references:{},attributedClaims:{}},manuscriptType:"none",referencePapers:new Map,uploadStates:{}},K=An("citations"),W=An("citations-update");var Ye=class{constructor(r){this.host=r;this.state={...Dt};this.host.addController(this),this.provider=new $n(this.host,{context:K,initialValue:this.state}),this.updateProvider=new $n(this.host,{context:W,initialValue:e=>{this.applyUserPatch(e)}})}hostConnected(){}getState(){return this.state}getActiveTab(){return this.state.activeTab}applyUserPatch(r){let e=this.state;this.setData(r),this.state.activeTab!==e.activeTab&&this.onTabChange?.(this.state.activeTab),this.state.reviewed!==e.reviewed&&this.onReviewedChange?.(this.state.reviewed,e.reviewed)}setData(r){let e=typeof r=="function"?r(this.state):r;this.state={...this.state,...e},this.provider.setValue(this.state),this.host.requestUpdate()}reset(){this.state={...Dt},this.provider.setValue(this.state),this.host.requestUpdate()}};import{css as Hi,html as De,nothing as Vi}from"lit";var Jn=["APA","MLA","AMA","Chicago","Turabian","IEEE"];function R(n,r){return n?r?`<i>${n}</i>`:n:""}function I(n){return(n??"").trim().replace(/\.+$/,"")}function _t(n){return n.replace(/^https?:\/\/(?:dx\.)?doi\.org\//i,"").replace(/^doi:\s*/i,"").trim()}function ke(n){return`https://doi.org/${_t(n)}`}function $(n){return n.endsWith(".")?n:`${n}.`}function Ot(n,r){return r?`${n},`:$(n)}function Ft(n){return n.replace(/\./g,". ").split(/\s+/).map(r=>r.replace(/\./g,"").trim()).filter(r=>r.length>0)}function zt(n,r){let t=Ft(n).map(i=>`${i[0]}.`).join(" ");return!r&&!t?"":r?t?`${r}, ${t}`:r:t}function J(n,r){return!r&&!n?"":r?n?`${r}, ${n}`:r:n}function Ut(n,r){let t=Ft(n).map(i=>`${i[0]}.`).join(" ");return!r&&!t?"":r?t?`${t} ${r}`:r:t}function Z(n,r){return`${n} ${r}`.trim()}function Bt(n,r){let t=Ft(n).map(i=>i[0]).join("");return!r&&!t?"":r?t?`${r} ${t}`:r:t}function Ht(n){let r=n.length>0&&n[n.length-1][2]==="et al.";return{authors:r?n.slice(0,-1):n,truncated:r}}function P(n,r){let{authors:e,truncated:t}=Ht(n);if(e.length===0)return"";if(t||e.length>=r.etAlThreshold)return e.slice(0,r.etAlKeep).map((c,d)=>(d>0&&r.formatSubsequent?r.formatSubsequent:r.formatName)(c[0],c[1])).join(r.separator)+r.etAlString;let a=e.map((l,s)=>(s>0&&r.formatSubsequent?r.formatSubsequent:r.formatName)(l[0],l[1]));return a.length===1?a[0]:a.length===2?`${a[0]}${r.lastSeparator}${a[1]}`:`${a.slice(0,-1).join(r.separator)}${r.lastSeparator}${a[a.length-1]}`}function Ln(n,r){let e=P(n.authors,{formatName:zt,etAlThreshold:21,etAlKeep:19,separator:", ",lastSeparator:", & ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=n.journal?R(n.journal,r):"",o=n.volume?R(n.volume,r):"",l=n.pages||"",s=n.doi?ke(n.doi):"",c="";return e&&(c+=`${e} `),c+=`(${t}).`,i&&(c+=` ${i}.`),a&&(c+=` ${a}`,o&&(c+=`, ${o}`),l&&(c+=`, ${l}`),c+="."),s&&(c+=` ${s}`),c}function Nn(n,r){let e=P(n.authors,{formatName:zt,etAlThreshold:21,etAlKeep:19,separator:", ",lastSeparator:", & ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=i?R(i,r):"",o=n.publisher||"",l=n.doi?ke(n.doi):"",s="";return e&&(s+=`${e} `),s+=`(${t}).`,a&&(s+=` ${a}.`),o&&(s+=` ${o}.`),l&&(s+=` ${l}`),s}function Dn(n,r){let e=P(n.authors,{formatName:zt,etAlThreshold:21,etAlKeep:19,separator:", ",lastSeparator:", & ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=n.journal?R(n.journal,r):"",o=n.pages||"",l=n.doi?ke(n.doi):"",s="";return e&&(s+=`${e} `),s+=`(${t}).`,i&&(s+=` ${i}.`),a&&(s+=` In ${a}`,o&&(s+=` (pp. ${o})`),s+="."),l&&(s+=` ${l}`),s}function _n(n){let r=n.guessed_type;return r==="book"?{plain:Nn(n,!1),html:Nn(n,!0)}:r==="inproceedings"?{plain:Dn(n,!1),html:Dn(n,!0)}:{plain:Ln(n,!1),html:Ln(n,!0)}}function On(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:3,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.volume?`vol. ${n.volume}`:"",o=n.year||"",l=n.pages?`pp. ${n.pages}`:"",s=n.doi?`${ke(n.doi)}.`:"",c=[];e&&c.push($(e)),t&&c.push(`"${t}."`);let d=[i,a,o,l].filter(u=>u);return d.length>0&&c.push(d.join(", ")+"."),s&&c.push(s),c.join(" ")}function Fn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:3,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=n.publisher||"",a=n.year||"",o=[];e&&o.push($(e)),t&&o.push(R(t,r)+".");let l=[i,a].filter(s=>s);return l.length>0&&o.push(l.join(", ")+"."),o.join(" ")}function zn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:3,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.year||"",o=n.pages?`pp. ${n.pages}`:"",l=[];e&&l.push($(e)),t&&l.push(`"${t}."`);let s=[i,a,o].filter(c=>c);return s.length>0&&l.push(s.join(", ")+"."),l.join(" ")}function Oi(n){let r=n.guessed_type;return r==="book"?{plain:Fn(n,!1),html:Fn(n,!0)}:r==="inproceedings"?{plain:zn(n,!1),html:zn(n,!0)}:{plain:On(n,!1),html:On(n,!0)}}function Un(n,r){let e=P(n.authors,{formatName:Bt,etAlThreshold:7,etAlKeep:3,separator:", ",lastSeparator:", ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.year||"",o=n.volume||"",l=n.pages||"",s=n.doi?_t(n.doi):"",c=s?`doi:${s}`:"",d=[];if(e&&d.push($(e)),t&&d.push(`${t}.`),i){let u=a;o&&(u+=u?`;${o}`:o),l&&(u+=u?`:${l}`:l),d.push(`${i}.`),u&&d.push(`${u}.`)}return c&&d.push(c),d.join(" ")}function Bn(n,r){let e=P(n.authors,{formatName:Bt,etAlThreshold:7,etAlKeep:3,separator:", ",lastSeparator:", ",etAlString:", et al."}),t=I(n.title),i=t?R(t,r):"",a=n.publisher||"",o=n.year||"",l=[];e&&l.push($(e)),i&&l.push(`${i}.`);let s=[a,o].filter(c=>c).join("; ");return s&&l.push(`${s}.`),l.join(" ")}function Hn(n,r){let e=P(n.authors,{formatName:Bt,etAlThreshold:7,etAlKeep:3,separator:", ",lastSeparator:", ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.year||"",o=n.pages||"",l=[];if(e&&l.push($(e)),t&&l.push(`${t}.`),i){let s=[a,o].filter(c=>c).join(":");l.push(`In: ${i}.`),s&&l.push(`${s}.`)}return l.join(" ")}function Fi(n){let r=n.guessed_type;return r==="book"?{plain:Bn(n,!1),html:Bn(n,!0)}:r==="inproceedings"?{plain:Hn(n,!1),html:Hn(n,!0)}:{plain:Un(n,!1),html:Un(n,!0)}}function Vn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=n.journal?R(n.journal,r):"",o=n.volume||"",l=n.pages||"",s=n.doi?`${ke(n.doi)}.`:"",c=[];if(e&&c.push($(e)),c.push($(t)),i&&c.push(`"${i}."`),a){let d=a;o&&(d+=` ${o}`),l&&(d+=`: ${l}`),c.push(`${d}.`)}return s&&c.push(s),c.join(" ")}function qn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=i?R(i,r):"",o=n.publisher||"",l=[];return e&&l.push($(e)),l.push($(t)),a&&l.push(`${a}.`),o&&l.push(`${o}.`),l.join(" ")}function jn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=n.year||"n.d.",i=I(n.title),a=n.journal?R(n.journal,r):"",o=n.pages||"",l=[];if(e&&l.push($(e)),l.push($(t)),i&&l.push(`"${i}."`),a){let s=o?`In ${a}, ${o}`:`In ${a}`;l.push(`${s}.`)}return l.join(" ")}function zi(n){let r=n.guessed_type;return r==="book"?{plain:qn(n,!1),html:qn(n,!0)}:r==="inproceedings"?{plain:jn(n,!1),html:jn(n,!0)}:{plain:Vn(n,!1),html:Vn(n,!0)}}function Kn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.volume||"",o=n.year||"",l=n.pages||"",s=n.doi?`${ke(n.doi)}.`:"",c=[];if(e&&c.push($(e)),t&&c.push(`"${t}."`),i){let d=i;a&&(d+=` ${a}`),o&&(d+=` (${o})`),l&&(d+=`: ${l}`),c.push(`${d}.`)}return s&&c.push(s),c.join(" ")}function Wn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=t?R(t,r):"",a=n.publisher||"",o=n.year||"",l=[];e&&l.push($(e)),i&&l.push(`${i}.`);let s=[a,o].filter(c=>c).join(", ");return s&&l.push(`${s}.`),l.join(" ")}function Gn(n,r){let e=P(n.authors,{formatName:J,formatSubsequent:Z,etAlThreshold:4,etAlKeep:1,separator:", ",lastSeparator:", and ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.year||"",o=n.pages||"",l=[];if(e&&l.push($(e)),t&&l.push(`"${t}."`),i){let s=`In ${i}`;a&&(s+=` (${a})`),o&&(s+=`: ${o}`),l.push(`${s}.`)}return l.join(" ")}function Ui(n){let r=n.guessed_type;return r==="book"?{plain:Wn(n,!1),html:Wn(n,!0)}:r==="inproceedings"?{plain:Gn(n,!1),html:Gn(n,!0)}:{plain:Kn(n,!1),html:Kn(n,!0)}}function Qn(n,r){let e=P(n.authors,{formatName:Ut,etAlThreshold:6,etAlKeep:1,separator:", ",lastSeparator:" and ",etAlString:", et al."}),t=I(n.title),i=n.journal?R(n.journal,r):"",a=n.volume?`vol. ${n.volume}`:"",o=n.pages?`pp. ${n.pages}`:"",l=n.year||"",s=n.doi?_t(n.doi):"",c=s?`doi: ${s}.`:"",d=[i,a,o,l].filter(f=>f),u=d.length>0||!!c,p=!!t||u,m=[];return e&&m.push(Ot(e,p)),t&&m.push(u?`"${t},"`:`"${t}."`),d.length>0&&m.push(d.join(", ")+"."),c&&m.push(c),m.join(" ")}function Yn(n,r){let e=P(n.authors,{formatName:Ut,etAlThreshold:6,etAlKeep:1,separator:", ",lastSeparator:" and ",etAlString:", et al."}),t=I(n.title),i=n.publisher||"",a=n.year||"",o=!!(t||i||a),l=[];return e&&l.push(Ot(e,o)),t&&l.push(R(t,r)+"."),i&&l.push(i+(a?",":".")),a&&l.push(a+"."),l.join(" ")}function Xn(n,r){let e=P(n.authors,{formatName:Ut,etAlThreshold:6,etAlKeep:1,separator:", ",lastSeparator:" and ",etAlString:", et al."}),t=I(n.title),i=n.journal?`in ${R(n.journal,r)}`:"",a=n.year||"",o=n.pages?`pp. ${n.pages}`:"",l=[i,a,o].filter(u=>u),s=l.length>0,c=!!t||s,d=[];return e&&d.push(Ot(e,c)),t&&d.push(s?`"${t},"`:`"${t}."`),l.length>0&&d.push(l.join(", ")+"."),d.join(" ")}function Bi(n){let r=n.guessed_type;return r==="book"?{plain:Yn(n,!1),html:Yn(n,!0)}:r==="inproceedings"?{plain:Xn(n,!1),html:Xn(n,!0)}:{plain:Qn(n,!1),html:Qn(n,!0)}}function Zn(n,r){switch(n){case"APA":return _n(r);case"MLA":return Oi(r);case"AMA":return Fi(r);case"Chicago":return zi(r);case"Turabian":return Ui(r);case"IEEE":return Bi(r);default:return _n(r)}}var qi={MAJOR_INCONSISTENCY:{label:"Major inconsistency",short:"Major",tone:"bad"},MINOR_INCONSISTENCY:{label:"Minor inconsistency",short:"Minor",tone:"warn"},CORRECT:{label:"Correct",short:"Correct",tone:"fine"},SKIPPED:{label:"Skipped",short:"Skipped",tone:"neutral"}},ji={SUPPORTED:{label:"Supported",short:"Supported",tone:"fine"},INCONCLUSIVE:{label:"Inconclusive",short:"Inconclusive",tone:"warn"},NO_FULLTEXT:{label:"No full text",short:"No text",tone:"neutral"}},Je=["INCONCLUSIVE","NO_FULLTEXT","SUPPORTED"];function ee(n){return n.verification?.status??"SKIPPED"}function Ze(n){return qi[n]}function de(n){return ji[n]}function Ee(n,{pill:r=!1}={}){let e=n.short!==n.label,t=e?De`<span class="label-full">${n.label}</span
        ><span class="label-short" aria-hidden="true">${n.short}</span>`:n.label,i=n.tone==="fine"&&!r?"state-text":`state-label tone-${n.tone}`,a=e?n.label:Vi;return De`<span class=${i} title=${a}>${t}</span>`}var et=Hi`
  .state-text {
    color: var(--agys-ink-soft);
    font-size: 11px;
    white-space: nowrap;
  }
  .state-label {
    display: inline-flex;
    align-items: center;
    padding: 0 var(--agys-space-1);
    border-radius: var(--agys-radius-sm);
    font-size: 11px;
    font-weight: 600;
    line-height: 18px;
    white-space: nowrap;
  }
  .state-label.tone-fine {
    background: var(--agys-ok-soft);
    color: var(--agys-ok-ink);
  }
  .state-label.tone-bad {
    background: var(--agys-bad-soft);
    color: var(--agys-bad-ink);
  }
  .state-label.tone-warn {
    background: var(--agys-warn-soft);
    color: var(--agys-warn-ink);
  }
  .state-label.tone-neutral {
    background: var(--agys-sunken);
    color: var(--agys-ink-soft);
  }
  .label-short {
    display: none;
  }
  @container (width < 400px) {
    .label-full {
      position: absolute;
      width: 1px;
      height: 1px;
      overflow: hidden;
      clip-path: inset(50%);
      white-space: nowrap;
    }
    .label-short {
      display: inline;
    }
  }
`;function Vt(n){return De`${n.map((r,e)=>e?De` <span class="meta-item"
          ><span class="sep" aria-hidden="true">·</span>&nbsp;${r}</span
        >`:De`<span class="meta-item">${r}</span>`)}`}function tt(n,r){let e=nt(n),t=tr(r);return t?`${t} [${e}]`:`[${e}]`}function er(n,r){return tr(r)||`[${nt(n)}]`}function tr(n){let[r="",e=""]=n?.authors[0]??[];return[e||r,n?.year].filter(Boolean).join(", ")}function nt(n){return n.replace("ref-","")}function nr(n){let{authors:r,truncated:e}=Ht(n.ref.authors),t=r.map(([i,a])=>(a||i).trim());return t.length===0?"":e||t.length>2?`${t[0]} et al.`:t.join(" & ")}function rr(n){let r=n.claims.map(e=>e.verdict);return r.includes("SUPPORTED")?"supported":r.includes("INCONCLUSIVE")?"needs-attention":"unresolved"}function ve(n){return n.factCheck?.verdict??"INCONCLUSIVE"}function Wi(n){let r=n.map(e=>ve(e.item));return r.includes("SUPPORTED")?"SUPPORTED":r.includes("INCONCLUSIVE")?"INCONCLUSIVE":"NO_FULLTEXT"}function V(n,r){return n.find(e=>e.claims.some(t=>t.refs.some(i=>i.index===r)))}function Te(n,r=()=>!0){let e=new Map;for(let[i,a]of n.entries()){let o=(a.snippet||"").trim(),l=a.claim.trim(),s=o?`snippet: ${o}`:`claim: ${l}`,c=e.get(s);c||(c={snippet:o,byText:new Map},e.set(s,c));let d=c.byText.get(l)??[];d.push({item:a,index:i}),c.byText.set(l,d)}let t=[];for(let[i,{snippet:a,byText:o}]of e){let l=[];for(let[c,d]of o){let u={index:d[0].index,text:c,refs:d,verdict:Wi(d)};r(u)&&l.push(u)}if(l.length===0)continue;let s=l.flatMap(c=>c.refs).sort((c,d)=>c.index-d.index).map(c=>c.item.ref_id);t.push({key:i,snippet:a,refIds:[...new Set(s)],claims:l})}return t}function Gi(n){let{title:r="",doi:e}=n.ref,t=e?`"${r}" doi:${e}`:`"${r}"`,i=ee(n),a=n.verification?.discrepancies??[],o=a.length>0?`${i}: ${a.join("; ")}`:i;return`${t} ${o}`}function Qi(n){return n.refs.map(r=>`${r.item.ref_id} ${ve(r.item)}`).join(", ")}function qt(n){switch(n.kind){case"reference":return[{list:"references",key:n.entry.ref.id,finding:Gi(n.entry)}];case"attributedClaim":return[{list:"attributedClaims",key:`${n.group.key} | claim: ${n.claim.text}`,finding:Qi(n.claim)}];case"claimCard":return n.group.claims.flatMap(r=>qt({kind:"attributedClaim",group:n.group,claim:r}));default:return n}}function F(n,r){return qt(r).every(({list:e,key:t,finding:i})=>n.reviewed[e][t]?.finding===i)}function ir(n,r){return{reviewed:r.claims.filter(e=>F(n,{kind:"attributedClaim",group:r,claim:e})).length,total:r.claims.length}}function ar(n,r,e){let t={references:{...n.references},attributedClaims:{...n.attributedClaims}};for(let{list:i,key:a,finding:o}of r.flatMap(qt))e?t[i][a]={finding:o}:delete t[i][a];return t}function rt(n,r){return ar(n.reviewed,[r],!F(n,r))}function Yi(n){return n.activeTab==="CLAIMS"?Te(n.claims).flatMap(r=>r.claims.filter(e=>e.verdict==="SUPPORTED").map(e=>({kind:"attributedClaim",group:r,claim:e}))):Array.from(n.bibliographyMap.values()).filter(r=>r.verification?.status==="CORRECT").map(r=>({kind:"reference",entry:r}))}function or(n){return ar(n.reviewed,Yi(n),!0)}function sr(n){return n.activeTab==="CLAIMS"?{...n.reviewed,attributedClaims:{}}:{...n.reviewed,references:{}}}var Xi=new Intl.Segmenter(void 0,{granularity:"word"});function _e(n){return(n||"").normalize("NFKD").replace(/\p{M}/gu,"").replace(/[\p{P}\p{S}\p{Cf}]/gu,"").toLowerCase().replace(/ς/g,"\u03C3")}function it(n){let r=[],e=Xi.segment(n||"");for(let{segment:t,index:i,isWordLike:a}of e)a&&r.push({word:t,start:i,end:i+t.length});return r}function Oe(n){return it(n).map(r=>r.word)}function Ji(n,r){let e=n.length,t=r.length,i=Array.from({length:t+1},(a,o)=>o);for(let a=1;a<=e;a++){let o=[a];for(let l=1;l<=t;l++){let s=n[a-1]===r[l-1]?0:1;o[l]=Math.min(o[l-1]+1,i[l]+1,i[l-1]+s)}i=o}return i[t]}function Zi(n,r){let e=n.toLowerCase(),t=r.toLowerCase();if(e===t)return!0;if(e.length<3||t.length<3)return!1;if(e.startsWith(t)||t.startsWith(e)||e.endsWith(t)||t.endsWith(e))return!0;let i=Math.max(e.length,t.length),a=Math.floor(i*.25);return Math.abs(e.length-t.length)>a?!1:Ji(e,t)/i<=.25}function ea(n,r,e=0,t=r.length){let i=0;for(let a=e;a<t&&i<n.length;a++)(r[a]===n[i]||Zi(r[a],n[i]))&&i++;return i}function ta(n,r){let e=new Set(r.slice(0,Math.min(4,r.length)).map(i=>i.toLowerCase())),t=[];for(let i=0;i<n.length;i++)e.has(n[i].toLowerCase())&&t.push(i);return t.length>0?t:null}function na(n,r,e){return e!==void 0?{minStart:Math.max(0,e-r+1),maxStart:Math.min(n-r,e-1)}:{minStart:0,maxStart:n-r}}function ra(n,r,e,t,i,a){for(let o of e){let s=ea(n,r,o,o+t)/i;if(s>a.score&&(a.score=s,a.start=o,a.end=o+t),a.score>=1)return}}function at(n,r,e){let t=n.length;if(t===0||r.length===0)return null;let i={score:0,start:0,end:0},a=Math.max(1,Math.floor(t*.75)),o=Math.min(r.length,Math.ceil(t*1.35)),l=e===void 0?ta(r,n):null;for(let s=a;s<=o;s++){let{minStart:c,maxStart:d}=na(r.length,s,e),u=l?l.filter(p=>p>=c&&p<=d):Array.from({length:Math.max(0,d-c+1)},(p,m)=>c+m);if(ra(n,r,u,s,t,i),i.score>=1)break}return i.score<.6?null:{startIdx:i.start,endIdx:i.end,score:i.score}}function jt(n){return n==null?[]:typeof n=="string"?[n]:typeof n=="number"||typeof n=="boolean"?[String(n)]:Array.isArray(n)?n.flatMap(r=>jt(r)):typeof n=="object"?Object.values(n).flatMap(r=>jt(r)):[]}function ia(n,r){if(!n)return!0;if(n.length>r.length)return!1;let e=0;for(let t=0;t<r.length&&e<n.length;t++)n[e]===r[t]&&e++;return e===n.length}function Kt(n,r){let e=_e(n).trim();if(!e)return!0;let t=jt(r);for(let i of t){let a=_e(i);if(ia(e,a))return!0}return!1}var Ce=class{constructor(r){this.text=r;this.results=new Map;this.words=it(r),this.lowerWords=this.words.map(e=>e.word.toLowerCase())}find(r){let e=this.results.get(r);return e===void 0&&(e=this.search(r),this.results.set(r,e)),e}search(r){let e=Oe(r.trim()).map(i=>i.toLowerCase());if(e.length===0)return null;let t=this.findExact(e)??at(e,this.lowerWords);return t?{start:this.words[t.startIdx].start,end:this.words[t.endIdx-1].end}:null}findExact(r){let e=this.lowerWords.length-r.length;for(let t=0;t<=e;t++)if(r.every((i,a)=>this.lowerWords[t+a]===i))return{startIdx:t,endIdx:t+r.length,score:1};return null}};function lr(n){let r=[...new Set(n.flatMap(t=>[t.start,t.end]))].sort((t,i)=>t-i),e=[];for(let t=0;t+1<r.length;t++){let i=r[t],a=r[t+1],o=n.filter(l=>l.start<=i&&l.end>=a).map(l=>l.id);o.length>0&&e.push({start:i,end:a,ids:o})}return e}function Wt(n,r){return n==="all"||n===ee(r)}function cr(n,r){return n==="all"||n===r.verdict}function Gt(n){return Array.from(n.bibliographyMap.values()).sort((r,e)=>r.ref.id.localeCompare(e.ref.id,void 0,{numeric:!0}))}function ue(n){let r=n.searchQuery;return Gt(n).filter(e=>Wt(n.referenceFilter,e)&&(!r||Kt(r,e))&&!(n.hideReviewed&&F(n,{kind:"reference",entry:e})))}function Qt(n){return ue(n).find(r=>r.ref.id===n.selectedRefId)}function te(n){let r=n.searchQuery;return Te(n.claims,e=>cr(n.claimFilter,e)&&(!r||e.refs.some(t=>Kt(r,t.item)))).filter(e=>!(n.hideReviewed&&F(n,{kind:"claimCard",group:e})))}function Yt(n,r){let e=new Set(r.claims.map(i=>i.text));return(Te(n.claims).find(i=>i.key===r.key)?.claims??[]).filter(i=>!e.has(i.text))}function Xt(n,r=n.claimFilter){return Te(n.claims,e=>cr(r,e))}function dr(n,r){return Gt(n).filter(e=>Wt(r,e)).length}function ur(n,r){return Xt(n,r).reduce((e,t)=>e+t.claims.length,0)}function aa(n){return n.activeTab==="CLAIMS"?Xt(n).flatMap(r=>r.claims.map(e=>({kind:"attributedClaim",group:r,claim:e}))):Gt(n).filter(r=>Wt(n.referenceFilter,r)).map(r=>({kind:"reference",entry:r}))}function Jt(n){let r=aa(n);return{reviewed:r.filter(e=>F(n,e)).length,total:r.length}}function pr(n){return n.activeTab!=="CLAIMS"?Jt(n).reviewed:Xt(n).filter(r=>F(n,{kind:"claimCard",group:r})).reduce((r,e)=>r+e.claims.length,0)}function ot(n){if(n.activeTab==="CLAIMS"){let t=te(n),i=V(t,n.selectedClaimIndex);return{selections:t.map(a=>({selectedClaimIndex:a.claims[0].index})),current:i?{kind:"at",index:t.indexOf(i)}:{kind:"none"}}}let r=ue(n),e=r.findIndex(t=>t.ref.id===n.selectedRefId);return{selections:r.map(t=>({selectedRefId:t.ref.id})),current:e===-1?{kind:"none"}:{kind:"at",index:e}}}function hr(n,r,e){if(n.kind==="none")return{index:e===1?0:r-1,wrapped:!1};let t=(n.index+e+r)%r;return{index:t,wrapped:r>1&&t!==n.index+e}}function Zt(n){if(n.activeTab==="CLAIMS"){let e=V(te(n),n.selectedClaimIndex),t=e?.claims.find(i=>i.refs.some(a=>a.index===n.selectedClaimIndex));return e&&t&&{kind:"attributedClaim",group:e,claim:t}}let r=Qt(n);return r&&{kind:"reference",entry:r}}var oa={MAJOR_INCONSISTENCY:"unsupported",MINOR_INCONSISTENCY:"needs-attention",CORRECT:"supported",SKIPPED:"unresolved"},fr=["supported","unresolved","needs-attention","unsupported"];function sa(n){return oa[ee(n)]}function mr(n){if(n.activeTab==="CLAIMS")return te(n).filter(e=>e.snippet).map(e=>({quote:e.snippet,tone:rr(e)}));let r=new Map;for(let e of ue(n)){let t=e.ref.title;if(!t)continue;let i=sa(e),a=r.get(t);(!a||fr.indexOf(i)>fr.indexOf(a.tone))&&r.set(t,{quote:t,tone:i})}return[...r.values()]}function gr(n){if(n.activeTab==="CLAIMS"){let r=te(n);return V(r,n.selectedClaimIndex)?.snippet??""}return Qt(n)?.ref.title??""}function br(n,r){let e=ve(n)==="SUPPORTED"?"supported":"unresolved";return{quote:r,tone:e}}function vr(n,r){return n.length===r.length&&n.every((e,t)=>e.quote===r[t].quote&&e.tone===r[t].tone)}function st(n,r){let e=[n,...r.map(t=>t.quote)];return[...new Set(e.filter(Boolean))]}function Fe(n,r){let e=null;for(let t of n)r[t]&&(e===null||r[t].quote.length<r[e].quote.length)&&(e=t);return e}function yr(n,r){return n.size===r.size&&[...n].every(e=>r.has(e))}import{consume as Rr}from"@lit/context";import{css as Sa,html as L,LitElement as ka,nothing as ne}from"lit";import{customElement as Ea,property as tn,state as Ta}from"lit/decorators.js";function q(n,r,e){n.dispatchEvent(new CustomEvent(r,{detail:e,bubbles:!0,composed:!0}))}import{html as Re,nothing as lt}from"lit";import{customElement as la,property as en}from"lit/decorators";var pe=class extends O{constructor(){super(...arguments);this.name="";this.filled=!1}connectedCallback(){super.connectedCallback(),this.setAttribute("aria-hidden","true")}render(){return this.name}};pe.styles=U`
    :host {
      display: inline-block;
      flex: none;
      width: 1em;
      height: 1em;
      overflow: hidden;
      vertical-align: middle;
      font-family: 'Material Symbols Outlined';
      font-size: var(--agys-icon-md);
      font-weight: normal;
      font-style: normal;
      line-height: 1;
      letter-spacing: normal;
      text-transform: none;
      white-space: nowrap;
      word-wrap: normal;
      direction: ltr;
      font-feature-settings: 'liga';
      -webkit-font-smoothing: antialiased;
      user-select: none;
    }

    :host([size='xs']) {
      font-size: var(--agys-icon-xs);
    }

    :host([size='sm']) {
      font-size: var(--agys-icon-sm);
    }

    :host([size='lg']) {
      font-size: var(--agys-icon-lg);
    }

    :host([filled]) {
      font-variation-settings: 'FILL' 1;
    }
  `,h([en({type:String})],pe.prototype,"name",2),h([en({type:String,reflect:!0})],pe.prototype,"size",2),h([en({type:Boolean,reflect:!0})],pe.prototype,"filled",2),pe=h([la("agys-icon")],pe);var ct="Manuscript not loaded.";function dt(n,r,e){let{selected:t,reviewed:i,number:a}=e;return Re`
    <div
      class="card ${a===void 0?"":"numbered"} ${t?"selected":""} ${i?"reviewed":""}"
      role="listitem"
    >
      <button
        class="card-head"
        aria-expanded=${t?"true":"false"}
        aria-current=${t?"true":lt}
        @click=${()=>{t?(e.deselect(),r&&q(n,"show-in-manuscript",null)):(e.select(),q(n,"show-in-manuscript",null))}}
      >
        ${a===void 0?lt:Re`<span class="num">${a}</span>`}
        ${e.head}
      </button>
      ${t?e.detail():lt}
    </div>
  `}function ut(n,r,e){return Re`
    <button
      class="link review-action"
      title="Toggle with E"
      @click=${()=>e({reviewed:rt(n,r)})}
    >
      ${F(n,r)?"Mark as not reviewed":"Mark as reviewed"}
    </button>
  `}function pt(n,r,e){let t=r?()=>q(n,"show-in-manuscript",null):e.open;return Re`
    <button class="link ${e.className}" @click=${t}>
      ${r?"Back to manuscript":Re`
            ${e.label}
            ${e.trailingIcon?Re`<agys-icon name=${e.trailingIcon} size="sm"></agys-icon>`:lt}
          `}
    </button>
  `}import{css as ca}from"lit";var ht=ca`
  .cards {
    display: flex;
    flex-direction: column;
    gap: var(--agys-space-2);
    padding: var(--agys-space-2) var(--agys-space-2) var(--agys-space-4);
  }
  .cards > * {
    box-sizing: border-box;
    width: 100%;
    max-width: var(--cit-read-max);
    margin: 0 auto;
  }
  .card {
    border: 1px solid var(--agys-card-edge);
    border-radius: var(--agys-radius-md);
    background: var(--agys-card);
    color: var(--agys-ink);
    transition:
      background 0.12s ease,
      border-color 0.12s ease,
      box-shadow 0.12s ease;
  }
  .card:hover {
    border-color: var(--agys-card-edge-hover);
  }
  /*
   * A closed reviewed card recedes; opening it brings it back. Targets the
   * head's children so :focus-visible stays at full opacity. Deliberately uses
   * opacity rather than DESIGN.md's ink-soft rule so the whole card (title,
   * meta, badges) dims visibly against unreviewed cards.
   */
  .card.reviewed:not(.selected) .card-head > * {
    opacity: 0.6;
  }
  /* The head is the card's button; the open detail follows it. */
  .card-head {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
    box-sizing: border-box;
    width: 100%;
    padding: var(--agys-space-2) var(--agys-space-3);
    border: none;
    border-radius: inherit;
    background: none;
    color: inherit;
    font: inherit;
    font-family: var(--agys-font);
    text-align: left;
    cursor: pointer;
  }
  .card.numbered .card-head {
    grid-template-columns: var(--agys-control-h) minmax(0, 1fr);
    padding-left: var(--agys-space-1);
  }
  .card-head:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: 2px;
  }
  /* The selected card lifts off the list, ringed, and opens its detail. */
  .card.selected,
  .card.selected:hover {
    margin: var(--agys-space-1) auto;
    border-color: var(--agys-accent);
    box-shadow: 0 0 0 1px var(--agys-accent), var(--agys-lift-2);
  }
  .card.selected .card-head {
    padding: var(--agys-space-3) var(--agys-space-4) 0;
  }
  .card.numbered.selected .card-head,
  .card.numbered.selected .detail {
    padding-left: var(--agys-space-2);
  }
  .num {
    padding-right: var(--agys-space-2);
    text-align: right;
    color: var(--agys-ink-soft);
    font-family: var(--agys-font-mono);
    font-size: 11px;
    font-variant-numeric: tabular-nums;
    line-height: 16px;
  }
  .body {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  .title,
  .claim-text {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    font-size: 12px;
    line-height: 17px;
  }
  .title {
    font-weight: 600;
  }
  .card.selected .title,
  .card.selected .claim-text {
    display: block;
  }
  .meta {
    display: flex;
    align-items: baseline;
    flex-wrap: wrap;
    column-gap: var(--agys-space-1);
    color: var(--agys-ink-soft);
    font-size: 11px;
    line-height: 16px;
  }
  .sep {
    color: var(--agys-ink-faint);
  }
  .detail {
    display: flex;
    flex-direction: column;
    gap: var(--agys-space-2);
    padding: var(--agys-space-2) var(--agys-space-4) var(--agys-space-3);
    font-size: 12px;
    line-height: 17px;
  }
  .detail p {
    margin: 0;
  }
  .note {
    color: var(--agys-ink-soft);
  }
  .quote {
    margin: 0;
    padding-left: var(--agys-space-2);
    border-left: 2px solid var(--agys-rule);
  }
  .actions {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    column-gap: var(--agys-space-3);
  }
  .link {
    display: inline-flex;
    align-items: center;
    gap: var(--agys-space-1);
    min-height: var(--agys-control-h);
    padding: 0;
    border: none;
    background: none;
    color: var(--agys-accent-ink);
    font-family: var(--agys-font);
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }
  .link:hover {
    text-decoration: underline;
  }
  .link:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: 1px;
    border-radius: var(--agys-radius-sm);
  }
  .empty-state {
    padding: var(--agys-space-4);
    text-align: center;
    font-size: 13px;
    color: var(--agys-ink-soft);
  }
  /* A panel narrower than 400px tightens the gutters. */
  @container (width < 400px) {
    .cards {
      padding-inline: var(--agys-space-1);
    }
    .card-head {
      padding-inline: var(--agys-space-2);
    }
    .card.numbered .card-head {
      grid-template-columns:
        calc(var(--agys-space-4) + var(--agys-space-1))
        minmax(0, 1fr);
      padding-left: 0;
    }
    .card.selected .card-head,
    .card.numbered.selected .card-head,
    .card.selected .detail,
    .card.numbered.selected .detail {
      padding-inline: var(--agys-space-3);
    }
    .num {
      padding-right: var(--agys-space-1);
    }
  }
`;function ft(n,r){let e=n.referencePapers.get(r);switch(e?.kind){case void 0:case"unreadable":return;case"markdown":return e.content.trim()?e:void 0;case"pdf":return e;default:return e}}import{css as da,html as mt,LitElement as ua,nothing as xr}from"lit";import{customElement as pa,property as ha,state as wr}from"lit/decorators";var fa=2e3;async function ma(n){try{if(navigator.clipboard&&typeof navigator.clipboard.write=="function"&&typeof ClipboardItem<"u"){let r=new Blob([n.html],{type:"text/html"}),e=new Blob([n.plain],{type:"text/plain"});await navigator.clipboard.write([new ClipboardItem({"text/html":r,"text/plain":e})]);return}}catch{}try{if(navigator.clipboard&&typeof navigator.clipboard.writeText=="function"){await navigator.clipboard.writeText(n.plain);return}}catch{}try{let r=document.createElement("textarea");r.value=n.plain,r.style.position="fixed",r.style.left="-9999px",r.style.opacity="0",document.body.appendChild(r),r.focus(),r.select(),document.execCommand("copy"),r.remove()}catch(r){console.warn("Clipboard write failed:",r)}}var he=class extends ua{constructor(){super(...arguments);this.open=!1;this.feedbackTimer=0;this.handleClickOutside=()=>{this.closeDropdown()}}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("click",this.handleClickOutside),this.feedbackTimer&&window.clearTimeout(this.feedbackTimer)}toggleDropdown(e){e.stopPropagation(),this.open=!this.open,this.open?requestAnimationFrame(()=>{document.addEventListener("click",this.handleClickOutside)}):document.removeEventListener("click",this.handleClickOutside)}handleKeyDown(e){e.key==="Escape"&&this.open&&(e.preventDefault(),e.stopPropagation(),this.closeDropdown(),this.renderRoot.querySelector(".copy-btn")?.focus())}closeDropdown(){this.open=!1,document.removeEventListener("click",this.handleClickOutside)}async handleCopy(e,t){if(t.stopPropagation(),!this.ref)return;let i=Zn(e,this.ref);await ma(i),this.feedbackStyle=e,this.feedbackTimer&&window.clearTimeout(this.feedbackTimer),this.feedbackTimer=window.setTimeout(()=>{this.feedbackStyle=void 0},fa),this.dispatchEvent(new CustomEvent("citation-copied",{bubbles:!0,composed:!0}))}render(){return mt`
      <button
        class="copy-btn"
        @click=${e=>{this.toggleDropdown(e)}}
        @keydown=${this.handleKeyDown}
        aria-haspopup="menu"
        aria-expanded=${this.open?"true":"false"}
        title="Format reference"
      >
        Format reference
        <agys-icon class="dropdown-icon" name="arrow_drop_down"></agys-icon>
      </button>
      ${this.open?this.renderDropdown():xr}
    `}renderDropdown(){return mt`
      <div
        class="dropdown"
        role="menu"
        aria-label="Citation styles"
        @click=${e=>{e.stopPropagation()}}
        @keydown=${this.handleKeyDown}
      >
        ${Jn.map(e=>mt`
            <button
              class="dropdown-item"
              role="menuitem"
              @click=${t=>{this.handleCopy(e,t)}}
            >
              ${e}
              ${this.feedbackStyle===e?mt`<agys-icon class="check" name="check" size="sm"
                  ></agys-icon>`:xr}
            </button>
          `)}
      </div>
    `}};he.styles=da`
    :host {
      position: relative;
      display: inline-block;
      margin-left: auto;
    }
    .copy-btn {
      display: inline-flex;
      align-items: center;
      height: 24px;
      background: none;
      border: none;
      cursor: pointer;
      font-size: 11px;
      font-weight: 600;
      font-family: inherit;
      color: var(--agys-accent-ink);
      padding: 0 8px;
      border-radius: var(--agys-radius-sm);
      transition: background 0.12s ease;
    }
    .copy-btn:hover {
      background: var(--agys-accent-soft);
    }
    .copy-btn:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 1px;
    }
    .dropdown-icon {
      margin-left: -2px;
      margin-right: -4px;
    }
    .dropdown {
      position: absolute;
      right: 0;
      top: 100%;
      margin-top: 4px;
      background: var(--agys-paper);
      border: none;
      border-radius: var(--agys-radius-md);
      box-shadow: var(--agys-lift-2);
      z-index: 100;
      min-width: 150px;
      padding: 4px;
    }
    .dropdown-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      width: 100%;
      height: var(--agys-control-h);
      padding: 0 10px;
      border: none;
      border-radius: var(--agys-radius-sm);
      background: none;
      cursor: pointer;
      font-size: 12px;
      font-family: inherit;
      color: var(--agys-ink);
      text-align: left;
      white-space: nowrap;
    }
    .dropdown-item:hover {
      background: var(--agys-hover);
    }
    .check {
      color: var(--agys-ok);
      margin-left: 8px;
    }
  `,h([ha({attribute:!1})],he.prototype,"ref",2),h([wr()],he.prototype,"open",2),h([wr()],he.prototype,"feedbackStyle",2),he=h([pa("citations-copy-dropdown")],he);import{css as va,html as Tr,LitElement as ya}from"lit";import{customElement as xa,state as Cr}from"lit/decorators.js";import{customElement as ga,property as z}from"lit/decorators";import{classMap as ba}from"lit/directives/class-map.js";function Sr(n,r){for(let e of n.getAttributeNames())(e==="title"||e.startsWith("aria-"))&&console.warn(`<${n.localName}> ignores ${e}; ${r}`)}var M=class extends O{constructor(){super();this.variant="secondary";this.disabled=!1;this.leadingIcon="";this.trailingIcon="";this.label="";this.tooltip="";this.iconOnly=!1;this.controls=[];this.describedBy=[];this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Sr(this,"use label, tooltip, pressed, expanded, haspopup, controls or describedBy.")}updated(e){(e.has("iconOnly")||e.has("label"))&&this.iconOnly&&!this.label&&console.warn("<agys-button icon-only> needs a label.",this);let t=this.renderRoot.querySelector("button");t&&(e.has("controls")&&"ariaControlsElements"in t&&(t.ariaControlsElements=kr(this.controls)),e.has("describedBy")&&"ariaDescribedByElements"in t&&(t.ariaDescribedByElements=kr(this.describedBy)))}get buttonClasses(){return ba({"has-leading-icon":!!this.leadingIcon,"has-trailing-icon":!!this.trailingIcon,"icon-only":this.iconOnly})}render(){return A`<button
      type="button"
      class=${this.buttonClasses}
      ?disabled=${this.disabled}
      aria-label=${this.label||_}
      title=${this.tooltip||_}
      aria-pressed=${Er(this.pressed)}
      aria-expanded=${Er(this.expanded)}
      aria-haspopup=${this.haspopup??_}
    >${this.renderIcon(this.leadingIcon)}${this.iconOnly?_:A`<slot></slot>${this.renderIcon(this.trailingIcon)}`}</button>`}renderIcon(e){return e?A`<agys-icon name=${e}></agys-icon>`:_}};M.shadowRootOptions={...O.shadowRootOptions,delegatesFocus:!0},M.styles=U`
    :host {
      display: inline-flex;
      flex: none;
      vertical-align: middle;
      /* On :host so <agys-button-group> can square inner corners. */
      border-radius: var(--agys-radius-sm);
    }

    /* :host wins over the UA [hidden] rule, so restate it. */
    :host([hidden]) {
      display: none;
    }

    :host([size='sm']) {
      --_button-h: 24px;
      --_button-pad: var(--agys-space-2);
      --_button-icon-pad: var(--agys-space-1);
      --_button-icon-size: var(--agys-icon-sm);
    }

    button {
      display: inline-flex;
      align-items: center;
      /* Set --agys-button-justify: flex-start for menu-style rows. */
      justify-content: var(--agys-button-justify, center);
      gap: var(--agys-space-1);
      box-sizing: border-box;
      width: 100%;
      height: var(--_button-h, var(--agys-control-h));
      min-width: var(--_button-h, var(--agys-control-h));
      margin: 0;
      padding: 0 var(--_button-pad, var(--agys-space-3));
      border: none;
      border-radius: inherit;
      background: var(--agys-control);
      color: var(--agys-ink);
      font-family: var(--agys-font);
      font-size: 12px;
      font-weight: 500;
      line-height: 1;
      white-space: nowrap;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease,
        opacity 0.15s ease;
    }

    button.has-leading-icon {
      padding-inline-start: var(--_button-icon-pad, var(--agys-space-2));
    }

    button.has-trailing-icon {
      padding-inline-end: var(--_button-icon-pad, var(--agys-space-2));
    }

    button.icon-only {
      padding: 0;
    }

    agys-icon {
      font-size: var(--_button-icon-size, var(--agys-icon-md));
    }

    button:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }

    button:hover:not(:disabled) {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }

    button:active:not(:disabled) {
      background: var(--agys-pressed);
    }

    /* Secondary: ink label, soft-ink icons. */
    :host([variant='secondary']) button:not(:disabled) agys-icon {
      color: var(--agys-ink-soft);
    }

    /* Tonal: there is no on-accent ink token for a solid accent fill. */
    :host([variant='primary']) button {
      background: var(--agys-accent-soft);
      color: var(--agys-accent-ink);
    }

    :host([variant='primary']) button:hover:not(:disabled) {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 7%);
    }

    :host([variant='primary']) button:active:not(:disabled) {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 12%);
    }

    :host([variant='ghost']) button {
      background: transparent;
      color: var(--agys-ink-soft);
    }

    :host([variant='ghost']) button:hover:not(:disabled) {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }

    :host([variant='ghost']) button:active:not(:disabled) {
      background: var(--agys-pressed);
    }

    :host([variant='danger']) button {
      background: var(--agys-bad-soft);
      color: var(--agys-bad-ink);
    }

    :host([variant='danger']) button:hover:not(:disabled) {
      background: var(--agys-bad-hover);
      color: var(--agys-bad-ink);
    }

    :host([variant='danger']) button:active:not(:disabled) {
      background: var(--agys-bad-pressed);
    }

    :host([variant='warn']) button {
      background: var(--agys-warn-soft);
      color: var(--agys-warn-ink);
    }

    :host([variant='warn']) button:hover:not(:disabled) {
      background: var(--agys-warn-hover);
      color: var(--agys-warn-ink);
    }

    :host([variant='warn']) button:active:not(:disabled) {
      background: var(--agys-warn-pressed);
    }

    :host([pressed]) button {
      background: var(--agys-accent-soft);
      color: var(--agys-accent-ink);
    }

    :host([pressed]) button:hover:not(:disabled) {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 7%);
      color: var(--agys-accent-ink);
    }

    :host([pressed]) button:active:not(:disabled) {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 12%);
    }

    /* Last, so it beats the variant and pressed fills. */
    :host button:disabled {
      background: var(--agys-sunken);
      color: var(--agys-ink-faint);
      cursor: not-allowed;
    }

    :host([variant='ghost']:not([pressed])) button:disabled {
      background: transparent;
    }

    @media (prefers-reduced-motion: reduce) {
      button {
        transition: none;
      }
    }
  `,h([z({type:String,reflect:!0})],M.prototype,"variant",2),h([z({type:String,reflect:!0})],M.prototype,"size",2),h([z({type:Boolean,reflect:!0})],M.prototype,"disabled",2),h([z({type:String,attribute:"leading-icon"})],M.prototype,"leadingIcon",2),h([z({type:String,attribute:"trailing-icon"})],M.prototype,"trailingIcon",2),h([z({type:String})],M.prototype,"label",2),h([z({type:String})],M.prototype,"tooltip",2),h([z({type:Boolean,reflect:!0,attribute:"icon-only"})],M.prototype,"iconOnly",2),h([z({type:Boolean,reflect:!0})],M.prototype,"pressed",2),h([z({type:Boolean})],M.prototype,"expanded",2),h([z({type:String})],M.prototype,"haspopup",2),h([z({attribute:!1})],M.prototype,"controls",2),h([z({attribute:!1})],M.prototype,"describedBy",2),M=h([ga("agys-button")],M);function kr(n){return n.length?[...n]:null}function Er(n){return n===void 0?_:n?"true":"false"}var wa=2e3,ye=class extends ya{constructor(){super(...arguments);this.message="";this.visible=!1}show(e,t=wa){this.timerId&&clearTimeout(this.timerId),this.message=e,this.visible=!0,this.timerId=setTimeout(()=>{this.visible=!1,this.timerId=void 0},t)}render(){return this.visible?Tr`
      <div class="snackbar">
        <span>${this.message}</span>
        <agys-button
          class="dismiss"
          variant="ghost"
          icon-only
          leading-icon="close"
          label="Dismiss"
          tooltip="Dismiss"
          @click=${()=>{this.visible=!1}}
        ></agys-button>
      </div>
    `:Tr``}};ye.styles=[va`
      .snackbar {
        position: fixed;
        bottom: 16px;
        left: 50%;
        transform: translateX(-50%);
        background-color: var(--agys-paper);
        color: var(--agys-ink);
        border: none;
        padding: 8px 8px 8px 14px;
        border-radius: var(--agys-radius-md);
        display: flex;
        align-items: center;
        gap: 12px;
        box-shadow: var(--agys-lift-2);
        font-size: 12px;
        z-index: 1000;
      }
    `],h([Cr()],ye.prototype,"message",2),h([Cr()],ye.prototype,"visible",2),ye=h([xa("citations-snackbar")],ye);var Ir=["title","authors","year","journal","pages","doi"],Mr={title:"Title",authors:"Authors",year:"Year",journal:"Journal",pages:"Pages",doi:"DOI"},Ca="web_search",Ra="Reference style copied!",Ma=1e3;function nn(n){return n==null?"":Array.isArray(n)?n.map(r=>Array.isArray(r)?r.slice(0,2).join(" ").trim():nn(r)).join(", "):String(n)}function Pr(n){let r=String(n).toLowerCase();return r==="partial"?"match-partial":r==="no"?"match-no":""}function Ia(n){let r=n.verification?.matched_fields??{};return Ir.filter(e=>{let t=r[e]?.match;return t!==void 0&&Pr(t)!==""})}var G=class extends ka{constructor(){super(...arguments);this.dispatchUpdate=()=>{};this.documentSource={kind:"manuscript"};this.revealSelectedId=0;this.manuscriptSearch={kind:"searched",notFound:new Set}}updated(e){let t=this.state?.selectedRefId;!t||!(e.has("state")&&e.get("state")?.selectedRefId!==t)&&!e.has("revealSelectedId")||requestAnimationFrame(()=>{this.renderRoot.querySelector(".card.selected")?.scrollIntoView({behavior:"smooth",block:"nearest"})})}handleCitationCopied(){this.renderRoot.querySelector("citations-snackbar")?.show(Ra,Ma)}render(){let e=this.state;if(!e)return L``;let t=ue(e);return L`
      ${t.length===0?L`<div class="empty-state">No references match the selected filters.</div>`:L`
            <div class="cards" role="list">
              ${t.map(i=>this.renderCard(i,e))}
            </div>
          `}
      <citations-snackbar></citations-snackbar>
    `}renderCard(e,t){let{ref:i}=e,a=t.selectedRefId===i.id,o=Ze(ee(e)),l=[nr(e),i.year,i.journal].filter(d=>!!d),s=F(t,{kind:"reference",entry:e}),c=s?[...l,L`<span class="reviewed-tag">Reviewed</span>`]:l;return dt(this,this.documentSource.kind!=="manuscript",{selected:a,reviewed:s,select:()=>this.dispatchUpdate({selectedRefId:i.id}),deselect:()=>this.dispatchUpdate({selectedRefId:void 0}),number:nt(i.id),head:L`
        <span class="body">
          <span class="title">${i.title||"(No title)"}</span>
          ${c.length?L`<span class="meta">${Vt(c)}</span>`:ne}
          ${o.tone==="fine"?ne:this.renderState(e,o)}
        </span>
      `,detail:()=>this.renderDetail(e,t)})}renderState(e,t){let i=Ee(t),a=Ia(e).map(o=>Mr[o]).join(", ");return L`
      <span class="meta">
        ${Vt(a?[i,L`<span class="differing-fields">${a}</span>`]:[i])}
      </span>
    `}renderDetail(e,t){let i=e.verification,a=ee(e),o=e.cited??t.claims.some(l=>l.ref_id===e.ref.id);return L`
      <div class="detail">
        ${o?ne:L`<p class="note">Not cited in the text.</p>`}
        ${a==="MAJOR_INCONSISTENCY"&&!i?.matched_source?L`
              <p class="note">
                Reference could not be found.
              </p>
            `:ne}
        ${a==="SKIPPED"?L`
              <p class="note">
                This reference wasn't checked against a database.
              </p>
            `:ne}
        ${this.renderNotFoundNote(e)}
        ${this.renderComparison(e)}
        <div class="actions">
          ${ut(t,{kind:"reference",entry:e},this.dispatchUpdate)}
          ${this.renderSourceLink(e,t)}
          <citations-copy-dropdown
            .ref=${e.ref}
            @citation-copied=${this.handleCitationCopied}
          ></citations-copy-dropdown>
        </div>
      </div>
    `}renderNotFoundNote(e){let t=e.ref.title,i=this.manuscriptSearch;return!t||i.kind==="searched"&&!i.notFound.has(t)?ne:L`
      <p class="note not-found-note">
        ${i.kind==="noText"?ct:"Not found in the manuscript's reference list; it may be paraphrased or split across lines."}
      </p>
    `}renderComparison(e){let t=e.verification?.matched_fields;if(!t)return ne;let i=e.verification?.matched_source,a=i===Ca?"web search result":`${i?.toLowerCase()??"database"} reference`;return L`
      <span class="meta-title">Metadata Comparison</span>
      <table class="diff-table">
        <thead>
          <tr>
            <th>Field</th>
            <th>Extracted from paper upload</th>
            <th>Closest matching ${a}</th>
            <th>Match</th>
          </tr>
        </thead>
        <tbody>
          ${Ir.map(o=>{let l=t[o];return l?L`
              <tr class="${Pr(l.match)}">
                <td class="diff-field">${Mr[o]}</td>
                <td>${nn(l.extracted)}</td>
                <td>${nn(l.found)}</td>
                <td>${l.match}</td>
              </tr>
            `:ne})}
        </tbody>
      </table>
    `}renderSourceLink(e,t){let i=e.ref.id,a=ft(t,i);if(!a)return ne;let o=this.documentSource;return pt(this,o.kind==="reference"&&o.refId===i,{className:"source-link",label:"Open source",open:()=>q(this,"show-source",{refId:i,document:a})})}};G.styles=[ht,et,Sa`
      :host {
        display: block;
        background: var(--agys-canvas);
        color: var(--agys-ink);
        font-family: var(--agys-font);
        overflow-y: auto;
      }
      .meta-title {
        color: var(--agys-ink-soft);
        font-size: 11px;
        font-weight: 600;
      }
      .diff-table {
        width: 100%;
        border-collapse: separate;
        border-spacing: 0 2px;
        font-size: 12px;
        text-align: left;
      }
      .diff-table th {
        padding: var(--agys-space-1) var(--agys-space-2);
        font-size: 11px;
        font-weight: 600;
        color: var(--agys-ink-soft);
      }
      .diff-table td {
        padding: var(--agys-space-1) var(--agys-space-2);
      }
      .diff-table td:first-child {
        border-radius: var(--agys-radius-sm) 0 0 var(--agys-radius-sm);
      }
      .diff-table td:last-child {
        border-radius: 0 var(--agys-radius-sm) var(--agys-radius-sm) 0;
      }
      .diff-field {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        color: var(--agys-ink-soft);
        text-transform: uppercase;
      }
      .diff-table tr.match-no td {
        background-color: var(--agys-bad-soft);
      }
      .diff-table tr.match-partial td {
        background-color: var(--agys-warn-soft);
      }
    `],h([Rr({context:K,subscribe:!0}),Ta()],G.prototype,"state",2),h([Rr({context:W})],G.prototype,"dispatchUpdate",2),h([tn({attribute:!1})],G.prototype,"documentSource",2),h([tn({type:Number})],G.prototype,"revealSelectedId",2),h([tn({attribute:!1})],G.prototype,"manuscriptSearch",2),G=h([Ea("citations-bib-tab")],G);import{consume as Lr}from"@lit/context";import{css as Fa,html as w,LitElement as za,nothing as B}from"lit";import{customElement as Ua,property as an,state as on}from"lit/decorators.js";import{consume as Ar}from"@lit/context";import{css as Pa,html as rn,LitElement as Aa,nothing as $r}from"lit";import{customElement as $a,property as La,state as Na}from"lit/decorators.js";var Da="Upload PDF",_a={uploading:"Uploading PDF\u2026",success:"Upload Replacement PDF",error:"Retry Upload"},Oa={success:"check_circle"},fe=class extends Aa{constructor(){super(...arguments);this.dispatchUpdate=()=>{}}get uploadState(){return this.refId?this.state?.uploadStates[this.refId]:void 0}setUploadState(e,t,i){this.dispatchUpdate(a=>({uploadStates:{...a.uploadStates,[e]:t},...i?{referencePapers:new Map(a.referencePapers).set(e,{kind:"pdf",url:i})}:{}}))}openFilePicker(e){e.stopPropagation();let t=this.renderRoot.querySelector("input");t&&(t.value="",t.click())}async handleFileSelected(e){let t=e.target.files?.[0],i=this.refId;if(!t||!i)return;let a=this.state?.bibliographyMap.get(i)?.ref.title??"";if(!t.name.toLowerCase().endsWith(".pdf")){this.setUploadState(i,{status:"error",message:"Only PDF files (.pdf) are supported."});return}this.setUploadState(i,{status:"uploading",message:`Uploading ${t.name} to uploads...`});try{let o=this.state?.conversationId||new URLSearchParams(window.location.search).get("conversationId")||"",s=(await It({file:t,conversation_id:o,filename:`${i}.pdf`,mime_type:"application/pdf"})).filename||`${i}.pdf`,d=`User uploaded PDF for reference ${a?`${i} (${a})`:i} to uploads as ${s}. Please run citations audit checks on this reference to verify its metadata against the paper, fact-check its attributed claims, and update verification.json and fact_check.json accordingly.`,u=window.sidecar?.agent,p=!1;if(u)try{await u.sendMessage(d,o),p=!0}catch{}let m=`./api/artifact?filename=${encodeURIComponent(s)}&conversationId=${encodeURIComponent(o)}`;this.setUploadState(i,{status:"success",filename:s,message:p?`Saved to uploads as ${s}. Citation audit checks requested from agent.`:`Saved to uploads as ${s}. Could not notify the agent \u2014 ask it to run citation audit checks on ${i}.`},m)}catch(o){let l=o instanceof Error?o.message:String(o);this.setUploadState(i,{status:"error",message:`Upload failed: ${l}`})}}render(){let e=this.uploadState,t=e?.status,i=t?_a[t]:Da,a=t?Oa[t]:void 0;return rn`
      <input
        type="file"
        hidden
        accept=".pdf,application/pdf"
        @change=${this.handleFileSelected}
      />
      <agys-button
        class="upload-btn"
        variant="primary"
        leading-icon="upload_file"
        ?disabled=${t==="uploading"}
        @click=${this.openFilePicker}
      >${i}</agys-button>
      ${e?.message&&t!=="error"?rn`
            <div class="upload-status-msg ${t}">
              ${a?rn`<agys-icon
                    class="upload-status-icon"
                    name=${a}
                    size="sm"
                  ></agys-icon>`:$r}
              ${e.message}
            </div>
          `:$r}
      <agys-alert
        class="upload-error"
        .message=${t==="error"?e?.message??"":""}
      ></agys-alert>
    `}};fe.styles=[Pa`
      :host {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
      }
      .upload-status-msg {
        font-size: 11px;
        line-height: 1.3;
      }
      .upload-status-msg.uploading {
        color: var(--agys-ink-soft);
      }
      .upload-status-msg.success {
        color: var(--agys-ok-ink);
        font-weight: 500;
      }
      .upload-status-icon {
        margin-right: 4px;
      }
    `],h([Ar({context:K,subscribe:!0}),Na()],fe.prototype,"state",2),h([Ar({context:W})],fe.prototype,"dispatchUpdate",2),h([La()],fe.prototype,"refId",2),fe=h([$a("citations-pdf-upload")],fe);function sn(n){let r=n.factCheck?.evidence;return Array.isArray(r)?r.map(e=>String(e||"").trim()).filter(Boolean):r?.trim()?[r.trim()]:[]}function Nr(n){return Je.map(r=>({verdict:r,count:n.filter(e=>e.verdict===r).length})).filter(({count:r})=>r>0)}var H=class extends za{constructor(){super(...arguments);this.dispatchUpdate=()=>{};this.documentSource={kind:"manuscript"};this.revealSelectedId=0;this.manuscriptSearch={kind:"searched",notFound:new Set};this.evidenceSnippetIndices=new Map;this.groups=[]}willUpdate(e){!e.has("state")||!this.state||(e.get("state")?.claims!==this.state.claims&&(this.openRowIndex=void 0,this.evidenceSnippetIndices=new Map),this.groups=te(this.state),this.activeGroup=V(this.groups,this.state.selectedClaimIndex),this.openRowIndex!==void 0&&V(this.groups,this.openRowIndex)!==this.activeGroup&&(this.openRowIndex=void 0))}updated(e){if(!this.activeGroup)return;let t=e.get("state");!(e.has("state")&&(!t||V(this.groups,t.selectedClaimIndex)!==this.activeGroup))&&!e.has("revealSelectedId")||this.renderRoot.querySelector(".card.selected")?.scrollIntoView({behavior:"smooth",block:"nearest"})}evidenceSnippetIndex(e,t){let i=this.evidenceSnippetIndices.get(e)??0;return Math.max(0,Math.min(i,t-1))}activeEvidenceSnippet(e,t){let i=sn(e);return i[this.evidenceSnippetIndex(t,i.length)]??""}cycleEvidenceSnippet(e,t,i){let a=sn(e),l=(this.evidenceSnippetIndex(t,a.length)+i+a.length)%a.length,s=new Map(this.evidenceSnippetIndices);s.set(t,l),this.evidenceSnippetIndices=s,q(this,"evidence-change",{claimIndex:t,quote:a[l]})}formatRefLabel(e){return tt(e,this.state?.bibliographyMap.get(e)?.ref)}toggleRow(e){let t=this.openRowIndex!==e;this.openRowIndex=t?e:void 0,t&&this.state?.selectedClaimIndex!==e&&this.dispatchUpdate({selectedClaimIndex:e}),(t||this.documentSource.kind!=="manuscript")&&q(this,"show-in-manuscript",null)}handleListKeydown(e){e.key!=="Escape"||this.openRowIndex===void 0||(e.preventDefault(),e.stopPropagation(),this.renderRoot.querySelector(".sub.open .sub-line")?.focus(),this.toggleRow(this.openRowIndex))}openReference(e){this.dispatchUpdate({activeTab:"BIBLIOGRAPHY",selectedRefId:e,referenceFilter:"all",searchQuery:"",hideReviewed:!1}),q(this,"show-in-manuscript",null)}render(){let e=this.state;return e?w`
      <div class="claims-list" @keydown=${this.handleListKeydown}>
        ${this.groups.length===0?w`<div class="empty-state">${e.claims.length===0?"No fact-checked claims.":"No claims match current filters."}</div>`:w`
              <div class="cards" role="list">
                ${this.groups.map(t=>this.renderCard(t,e))}
              </div>
            `}
      </div>
    `:w``}renderCard(e,t){let i=e===this.activeGroup,a=ir(t,e),o=a.total>0&&a.reviewed===a.total;return dt(this,this.documentSource.kind!=="manuscript",{selected:i,reviewed:o,select:()=>this.dispatchUpdate({selectedClaimIndex:e.claims[0].index}),deselect:()=>this.dispatchUpdate({selectedClaimIndex:void 0}),head:i?this.renderOpenHead(e):this.renderClosedHead(e,t,a),detail:()=>this.renderDetail(e,t)})}renderClosedHead(e,t,i){let a=Nr(e.claims),o=B;if(i.reviewed>0){let l=`${i.reviewed} of ${i.total} reviewed`;if(i.reviewed===i.total){let s=Yt(t,e);l=s.some(d=>!F(t,{kind:"attributedClaim",group:e,claim:d}))?`Reviewed (${s.length} hidden)`:"Reviewed"}o=w`<span class="reviewed-tag">${l}</span>`}return w`
      <span class="body">
        ${e.snippet?w`<span class="closed-source" title=${e.snippet}
              >“${e.snippet}”</span
            >`:w`<span class="closed-claim-list">
              ${e.claims.map(l=>w`<span class="closed-claim-item">${l.text}</span>`)}
            </span>`}
        <span class="meta closed-footer">
          ${a.map(({verdict:l,count:s})=>{let c=de(l);return Ee({...c,label:`${s} ${c.label}`,short:`${s} ${c.short}`},{pill:!0})})}
          ${o}
        </span>
        ${this.renderSnippetNote(e)}
      </span>
    `}renderOpenHead(e){return w`
      <span class="body">
        ${e.snippet?w`<span class="source-text">${e.snippet}</span>`:this.renderSnippetNote(e)}
      </span>
    `}renderDetail(e,t){return w`
      <div class="detail">
        ${e.snippet?this.renderSnippetNote(e):B}
        <span class="mini-label claims-title"
          >${e.claims.length===1?"Attributed claim":"Attributed claims"}</span
        >
        ${e.claims.map(i=>this.renderClaimBlock(t,e,i))}
        ${this.renderHiddenClaimsNote(t,e)}
      </div>
    `}renderHiddenClaimsNote(e,t){let i=Yt(e,t);if(i.length===0)return B;let a=Nr(i),o=i.length===1?"claim":"claims",l=a.length===1?`${i.length} ${de(a[0].verdict).label} ${o}`:`${i.length} ${o} (${a.map(({verdict:s,count:c})=>`${c} ${de(s).label}`).join(", ")})`;return w`
      <p class="note hidden-claims-note">${l} hidden by current filters.</p>
    `}renderClaimBlock(e,t,i){return w`
      <div class="claim-block">
        <div class="claim-top">
          <span class="claim-block-head">${i.text}</span>
          ${Ee(de(i.verdict),{pill:!0})}
        </div>
        ${i.refs.map(a=>this.renderReferenceRow(e,a))}
        <div class="actions claim-actions">
          ${ut(e,{kind:"attributedClaim",group:t,claim:i},this.dispatchUpdate)}
        </div>
      </div>
    `}renderReferenceRow(e,{item:t,index:i}){let a=this.openRowIndex===i,o=de(ve(t)),l=this.formatRefLabel(t.ref_id);return w`
      <div class="sub ${a?"open":""}">
        <button
          class="sub-line"
          aria-expanded=${a?"true":"false"}
          aria-label=${a?B:`${l}, ${o.label}`}
          @click=${()=>this.toggleRow(i)}
        >
          <span class="sub-src">${l}</span>
          <span class="sub-state">
            ${a?Ee(o,{pill:!0}):B}
          </span>
          <agys-icon
            class="chev"
            name=${a?"keyboard_arrow_down":"keyboard_arrow_right"}
          ></agys-icon>
        </button>
        ${a?this.renderRowDetail(e,t,i):B}
      </div>
    `}renderRowDetail(e,t,i){let a=w`
      <button
        class="link go-to-reference"
        @click=${()=>this.openReference(t.ref_id)}
      >
        Go to reference
      </button>
    `;if(!t.factCheck)return w`
        <div class="sub-open">
          <p class="note">This claim hasn't been fact-checked.</p>
          <div class="actions">${a}</div>
        </div>
      `;if(t.factCheck.verdict==="NO_FULLTEXT")return w`
        <div class="sub-open">
          <p class="note">
            The full text of this source wasn't available, so the claim
            couldn't be checked.
          </p>
          <citations-pdf-upload .refId=${t.ref_id}></citations-pdf-upload>
          <div class="actions">${a}</div>
        </div>
      `;let o=sn(t),l=this.activeEvidenceSnippet(t,i);return w`
      <div class="sub-open">
        ${t.factCheck.rationale?w`
              <div class="rationale-section">
                <span class="mini-label">Rationale</span>
                <p class="rationale">${t.factCheck.rationale}</p>
              </div>
            `:B}
        ${l?w`
              <figure class="evidence">
                <figcaption class="mini-label evidence-label">
                  Quoted from
                  ${er(t.ref_id,e.bibliographyMap.get(t.ref_id)?.ref)}
                </figcaption>
                <blockquote class="quote evidence-quote">${l}</blockquote>
              </figure>
            `:B}
        ${o.length>1?this.renderEvidenceControls(t,i,o.length):B}
        <div class="actions">
          ${l?this.renderEvidenceLink(e,t,i,l):B}
          ${a}
        </div>
      </div>
    `}renderEvidenceControls(e,t,i){return w`
      <div class="evidence-controls">
        <agys-button
          class="evidence-nav prev-btn"
          variant="ghost"
          icon-only
          leading-icon="chevron_left"
          label="Previous evidence snippet"
          tooltip="Previous snippet"
          @click=${()=>this.cycleEvidenceSnippet(e,t,-1)}
        ></agys-button>
        <span class="evidence-counter">
          ${this.evidenceSnippetIndex(t,i)+1} / ${i}
        </span>
        <agys-button
          class="evidence-nav next-btn"
          variant="ghost"
          icon-only
          leading-icon="chevron_right"
          label="Next evidence snippet"
          tooltip="Next snippet"
          @click=${()=>this.cycleEvidenceSnippet(e,t,1)}
        ></agys-button>
      </div>
    `}renderEvidenceLink(e,t,i,a){let o=ft(e,t.ref_id);if(!o)return B;let l=this.documentSource;return pt(this,l.kind==="evidence"&&l.claimIndex===i,{className:"evidence-link",label:"See evidence in source",trailingIcon:"open_in_new",open:()=>{e.selectedClaimIndex!==i&&this.dispatchUpdate({selectedClaimIndex:i}),q(this,"show-evidence",{claimIndex:i,quote:a,document:o})}})}renderSnippetNote(e){if(!e.snippet)return w`<span class="note snippet-note">No source snippet</span>`;let t=this.manuscriptSearch;return t.kind==="searched"&&!t.notFound.has(e.snippet)?B:w`
      <span class="snippet-missing">
        <span class="note snippet-note">
          ${t.kind==="noText"?ct:"Not found in the manuscript text; it may be paraphrased or split across lines."}
        </span>
      </span>
    `}};H.styles=[ht,et,Fa`
      :host {
        display: flex;
        flex-direction: column;
        min-height: 0;
        background: var(--agys-canvas);
        color: var(--agys-ink);
        font-family: var(--agys-font);
        overflow: hidden;
      }
      .claims-list {
        flex: 1;
        overflow-y: auto;
      }
      .mini-label {
        display: block;
        color: var(--agys-ink-soft);
        font-size: 10px;
        font-weight: 600;
        letter-spacing: 0.06em;
        line-height: 14px;
        text-transform: uppercase;
      }
      .source-text {
        display: block;
        padding: var(--agys-space-2) var(--agys-space-3);
        border-left: 3px solid var(--agys-ink-faint);
        border-radius: 0 var(--agys-radius-sm) var(--agys-radius-sm) 0;
        background: var(--agys-sunken);
        color: var(--agys-ink-soft);
        font-size: 13px;
        font-weight: 400;
        line-height: 19px;
      }
      .snippet-missing,
      .snippet-note {
        display: block;
      }
      .closed-source {
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
        color: var(--agys-ink);
        font-size: 13px;
        font-weight: 500;
        line-height: 19px;
      }
      .closed-claim-list {
        display: flex;
        flex-direction: column;
        gap: 2px;
        margin-top: var(--agys-space-1);
      }
      .closed-claim-item {
        display: block;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        color: var(--agys-ink-soft);
        font-size: 12px;
        line-height: 17px;
      }
      .closed-footer {
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: var(--agys-space-1);
        margin-top: var(--agys-space-2);
      }
      /*
       * Supported cards need no attention while scanning the list, so render
       * their collapsed chip quiet/unfilled while Inconclusive and No full text
       * keep their filled chips.
       */
      .closed-footer .state-label.tone-fine {
        background: transparent;
        border: 1px solid var(--agys-card-edge);
        color: var(--agys-ink-soft);
        font-weight: 500;
      }
      .reviewed-tag {
        padding-left: var(--agys-space-1);
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      .claim-block {
        padding: var(--agys-space-2) 0 var(--agys-space-1);
      }
      .claim-block + .claim-block {
        margin-top: var(--agys-space-2);
        padding-top: var(--agys-space-3);
        border-top: 1px solid var(--agys-rule);
      }
      .claims-title {
        padding-top: var(--agys-space-2);
      }
      .claims-title + .claim-block {
        padding-top: var(--agys-space-1);
      }
      .claim-actions {
        margin-top: var(--agys-space-1);
      }
      .claim-top {
        display: flex;
        align-items: flex-start;
        justify-content: space-between;
        gap: var(--agys-space-3);
        margin-bottom: var(--agys-space-2);
      }
      .claim-top .state-label {
        flex: none;
      }
      .claim-block-head {
        min-width: 0;
        font-size: 13px;
        font-weight: 600;
        line-height: 19px;
      }
      .sub + .sub {
        border-top: 1px solid var(--agys-rule);
      }
      .sub-line {
        display: grid;
        grid-template-columns: minmax(0, 1fr) auto auto;
        align-items: center;
        column-gap: var(--agys-space-2);
        box-sizing: border-box;
        width: calc(100% + 2 * var(--agys-space-2));
        min-height: var(--agys-control-h);
        margin: 0 calc(-1 * var(--agys-space-2));
        padding: 0 var(--agys-space-1) 0 var(--agys-space-2);
        border: none;
        border-radius: var(--agys-radius-sm);
        background: none;
        color: inherit;
        font: inherit;
        text-align: left;
        cursor: pointer;
      }
      .sub:not(.open) .sub-line:hover {
        background: var(--agys-hover);
      }
      .sub-line:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: -2px;
      }
      .sub-src {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
      .sub.open .sub-src {
        font-weight: 600;
      }
      /* Mute reference row badges so each claim's own badge leads. */
      .sub-state .state-label {
        font-weight: 500;
      }
      .sub-state .state-label.tone-warn {
        background: color-mix(in srgb, var(--agys-warn-soft) 50%, transparent);
        color: color-mix(in srgb, var(--agys-warn-ink) 75%, var(--agys-ink-soft));
      }
      .sub-state .state-label.tone-fine {
        background: transparent;
        border: 1px solid var(--agys-card-edge);
        color: var(--agys-ink-soft);
      }
      .sub-state .state-label.tone-neutral {
        background: color-mix(in srgb, var(--agys-sunken) 70%, transparent);
        color: var(--agys-ink-soft);
      }
      .chev {
        color: var(--agys-ink-soft);
      }
      .sub-open {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-3);
        margin-left: var(--agys-space-1);
        padding: var(--agys-space-2) 0 var(--agys-space-3) var(--agys-space-3);
        border-left: 2px solid var(--agys-rule);
      }
      .rationale-section,
      .evidence {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-1);
        margin: 0;
      }
      .rationale {
        color: var(--agys-ink);
        line-height: 18px;
      }
      .evidence-quote {
        padding: var(--agys-space-2) var(--agys-space-3);
        border-left: 2px solid var(--agys-ink-faint);
        border-radius: 0 var(--agys-radius-sm) var(--agys-radius-sm) 0;
        background: var(--agys-sunken);
        color: var(--agys-ink);
        font-style: italic;
        line-height: 18px;
      }
      .evidence-quote::before {
        content: '\\201C';
      }
      .evidence-quote::after {
        content: '\\201D';
      }
      .evidence-controls {
        display: flex;
        align-items: center;
        gap: var(--agys-space-1);
      }
      .evidence-counter {
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-variant-numeric: tabular-nums;
      }
      /* A panel narrower than 400px stacks each row's source over its state. */
      @container (width < 400px) {
        .sub-line {
          grid-template-columns: minmax(0, 1fr) auto;
          grid-template-areas: 'src chev' 'state chev';
          padding-block: var(--agys-space-1);
        }
        .sub-src {
          grid-area: src;
        }
        .sub-state {
          grid-area: state;
        }
        .chev {
          grid-area: chev;
        }
      }
    `],h([Lr({context:K,subscribe:!0}),on()],H.prototype,"state",2),h([Lr({context:W})],H.prototype,"dispatchUpdate",2),h([an({attribute:!1})],H.prototype,"documentSource",2),h([an({type:Number})],H.prototype,"revealSelectedId",2),h([an({attribute:!1})],H.prototype,"manuscriptSearch",2),h([on()],H.prototype,"openRowIndex",2),h([on()],H.prototype,"evidenceSnippetIndices",2),H=h([Ua("citations-claims-tab")],H);import{consume as Dr}from"@lit/context";import{css as Za,html as Pe,LitElement as eo,nothing as to}from"lit";import{customElement as no,property as ro,state as io}from"lit/decorators.js";import{customElement as Ba,property as Ha}from"lit/decorators";var Va=3e3,Me=class extends O{constructor(){super(...arguments);this.message="";this.timer=null}disconnectedCallback(){super.disconnectedCallback(),this.timer!==null&&this.clear()}show(e,{busy:t=!1}={}){this.cancelTimer(),this.message=e,!(!e||t)&&(this.timer=setTimeout(()=>{this.timer=null,this.message===e&&(this.message="")},Va))}clear(){this.cancelTimer(),this.message=""}cancelTimer(){this.timer!==null&&(clearTimeout(this.timer),this.timer=null)}render(){return A`<div class="status" role="status" part="status" title=${this.message||_}>${this.message}</div>`}};Me.styles=U`
    :host {
      display: block;
      min-width: 0;
    }

    .status {
      padding: 0 var(--agys-space-1);
      font-family: var(--agys-font-mono);
      font-size: 10.5px;
      letter-spacing: 0.01em;
      color: var(--agys-ink-soft);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      text-align: end;
    }
  `,h([Ha({type:String})],Me.prototype,"message",2),Me=h([Ba("agys-status")],Me);import{customElement as qa,property as ln}from"lit/decorators";import{classMap as ja}from"lit/directives/class-map.js";var Q=class extends O{constructor(){super();this.value="";this.active=!1;this.disabled=!1;this.spacePressed=!1;this.onKeyDown=e=>{e.target!==this||this.disabled||(e.key==="Enter"?this.click():e.key===" "&&(e.preventDefault(),this.spacePressed=!0))};this.onKeyUp=e=>{e.key!==" "||!this.spacePressed||(this.spacePressed=!1,this.disabled||this.click())};this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0}),this.addEventListener("mousedown",e=>{this.disabled&&e.preventDefault()}),this.addEventListener("keydown",this.onKeyDown),this.addEventListener("keyup",this.onKeyUp),this.addEventListener("blur",()=>{this.spacePressed=!1})}static get observedAttributes(){return[...super.observedAttributes,"hidden"]}attributeChangedCallback(e,t,i){super.attributeChangedCallback(e,t,i),e==="hidden"&&this.requestUpdate("hidden",t!==null)}connectedCallback(){super.connectedCallback(),this.setAttribute("role","tab")}get bar(){let e=this.parentElement;return e?.localName==="agys-tabs"?e:null}willUpdate(){let e=this.bar;e&&(this.active=this.value===e.value),this.setAttribute("aria-selected",String(this.active)),this.disabled?this.setAttribute("aria-disabled","true"):this.removeAttribute("aria-disabled");let t=e?e.tabStop===this:this.active&&!this.disabled;this.tabIndex=t?0:-1}updated(e){if(e.has("value")||e.has("disabled")||e.has("hidden"))for(let t of this.bar?.tabs??[])t!==this&&t.requestUpdate()}get tabClasses(){return ja({tab:!0,selected:this.active,disabled:this.disabled})}render(){return A`<span class=${this.tabClasses}><slot></slot></span>`}};Q.styles=U`
    :host {
      display: inline-flex;
      flex: none;
      border-radius: var(--agys-radius-sm) var(--agys-radius-sm) 0 0;
      outline: none;
    }

    :host([hidden]) {
      display: none;
    }

    /* Inset, because the bar scrolls and would clip an outer ring. */
    :host(:focus-visible) {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }

    .tab {
      position: relative;
      display: inline-flex;
      align-items: center;
      box-sizing: border-box;
      height: 34px;
      padding: 0 10px;
      border-radius: inherit;
      color: var(--agys-ink-soft);
      font: 500 12px/16px var(--agys-font);
      white-space: nowrap;
      user-select: none;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease;
    }

    .tab:hover:not(.disabled) {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }

    .tab.selected {
      color: var(--agys-ink);
    }

    .tab.selected::after {
      content: '';
      position: absolute;
      left: 8px;
      right: 8px;
      bottom: 0;
      height: 2px;
      border-radius: 2px 2px 0 0;
      background: var(--agys-accent);
    }

    .tab.disabled {
      color: var(--agys-ink-faint);
      cursor: not-allowed;
    }

    @media (prefers-reduced-motion: reduce) {
      .tab {
        transition: none;
      }
    }

    @media (forced-colors: active) {
      .tab.selected::after {
        background: Highlight;
      }
    }
  `,h([ln({reflect:!0})],Q.prototype,"value",2),h([ln({type:Boolean,reflect:!0})],Q.prototype,"active",2),h([ln({type:Boolean,reflect:!0})],Q.prototype,"disabled",2),Q=h([qa("agys-tab")],Q);import{customElement as Ka,property as Wa}from"lit/decorators";var Ie=class extends O{constructor(){super();this.currentValue="";this.refreshTabs=()=>{for(let e of this.tabs)e.requestUpdate()};this.onKeyDown=e=>{let t=this.enabledTabs;if(t.length===0)return;let i=this.tabFor(e.target),a=i?t.indexOf(i):-1;a<0&&(a=t.findIndex(c=>c.value===this.value));let o=t.length-1,l=getComputedStyle(this).direction==="rtl",s;switch(e.key){case(l?"ArrowLeft":"ArrowRight"):s=t[a<o?a+1:0];break;case(l?"ArrowRight":"ArrowLeft"):s=t[a>0?a-1:o];break;case"Home":s=t[0];break;case"End":s=t[o];break;default:return}e.preventDefault(),this.select(s)&&s.focus()};this.addEventListener("click",e=>{let t=this.tabFor(e.target);t&&this.select(t)}),this.addEventListener("keydown",this.onKeyDown)}get value(){return this.currentValue}set value(e){this.currentValue=e,this.refreshTabs()}connectedCallback(){super.connectedCallback(),this.setAttribute("role","tablist")}get tabs(){return Array.from(this.children).filter(e=>e instanceof Q)}get tabStop(){let e=this.enabledTabs;return e.find(t=>t.value===this.value)??e[0]}get enabledTabs(){return this.tabs.filter(e=>!e.disabled&&!e.hidden)}tabFor(e){let t=e instanceof Element?e.closest("agys-tab"):null;return t?.parentElement===this?t:null}select(e){let t=this.value;if(e.value===t)return!0;this.value=e.value;let i=new Event("change",{bubbles:!0,cancelable:!0});return this.dispatchEvent(i)?!0:(this.value=t,!1)}render(){return A`<slot @slotchange=${this.refreshTabs}></slot>`}};Ie.styles=U`
    :host {
      display: flex;
      gap: var(--agys-space-1);
      max-width: 100%;
      overflow-x: auto;
      scrollbar-width: none;
    }

    :host([hidden]) {
      display: none;
    }
  `,h([Wa({reflect:!0})],Ie.prototype,"value",1),Ie=h([Ka("agys-tabs")],Ie);import{css as Ga,html as re,LitElement as Qa,nothing as Ya}from"lit";import{customElement as Xa,property as cn,state as Ja}from"lit/decorators.js";var ie=class extends Qa{constructor(){super(...arguments);this.label="";this.items=[];this.open=!1;this.handleOutsidePress=e=>{e.composedPath().includes(this)||this.closeMenu()}}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("pointerdown",this.handleOutsidePress,!0)}optionButtons(){return[...this.renderRoot.querySelectorAll(".option")]}async openMenu(){this.open=!0,document.addEventListener("pointerdown",this.handleOutsidePress,!0),await this.updateComplete;let e=this.optionButtons();(e.find(t=>t.getAttribute("role")==="menuitemradio"&&t.getAttribute("aria-checked")==="true")??e[0])?.focus()}closeMenu(){this.open=!1,document.removeEventListener("pointerdown",this.handleOutsidePress,!0)}closeToTrigger(){this.closeMenu(),this.renderRoot.querySelector(".trigger")?.focus()}toggleMenu(){this.open?this.closeMenu():this.openMenu()}handleTriggerKeydown(e){e.key==="ArrowDown"&&!this.open&&(e.preventDefault(),this.openMenu())}handleMenuKeydown(e){let t=this.optionButtons(),i=t.indexOf(e.target),a=t.length-1,o;switch(e.key){case"ArrowDown":o=i===a?0:i+1;break;case"ArrowUp":o=i===0?a:i-1;break;case"Home":o=0;break;case"End":o=a;break;case"Escape":case"Tab":e.preventDefault(),e.stopPropagation(),this.closeToTrigger();return;default:e.stopPropagation();return}e.preventDefault(),t[o].focus()}select(e){this.closeToTrigger(),this.dispatchEvent(new CustomEvent("menu-select",{detail:{value:e},bubbles:!0,composed:!0}))}render(){return re`
      ${this.renderTrigger()}
      ${this.open?this.renderMenu():Ya}
    `}renderTrigger(){let e=this.trigger;if(e.kind==="icon")return re`
        <agys-button
          class="trigger"
          variant="ghost"
          icon-only
          leading-icon=${e.icon}
          label=${this.label}
          tooltip=${this.label}
          haspopup="menu"
          .expanded=${this.open}
          @click=${this.toggleMenu}
          @keydown=${this.handleTriggerKeydown}
        ></agys-button>
      `;let t=e.checked;return re`
      <agys-button
        class="trigger picker"
        trailing-icon="unfold_more"
        haspopup="menu"
        .expanded=${this.open}
        label="${this.label}: ${t.label}, ${t.count}"
        @click=${this.toggleMenu}
        @keydown=${this.handleTriggerKeydown}
      >
        <span class="picker-label">${t.label}</span>
        <span class="picker-count">${t.count}</span>
      </agys-button>
    `}renderMenu(){return re`
      <div
        class="menu ${this.trigger.kind==="icon"?"align-end":""}"
        role="menu"
        aria-label=${this.label}
        @keydown=${this.handleMenuKeydown}
      >
        ${this.items.map(e=>this.renderItem(e))}
      </div>
    `}isCheckedRadio(e){return e.kind==="radio"&&this.trigger.kind==="picker"&&e.value===this.trigger.checked.value}renderItem(e){switch(e.kind){case"divider":return re`<div class="divider" role="separator"></div>`;case"action":return re`
          <button
            class="option"
            role="menuitem"
            tabindex="-1"
            @click=${()=>this.select(e.value)}
          >
            <span></span>
            <span class="label">${e.label}</span>
          </button>
        `;case"radio":case"checkbox":{let t=e.kind==="radio"?this.isCheckedRadio(e):e.checked;return re`
          <button
            class="option"
            role=${e.kind==="radio"?"menuitemradio":"menuitemcheckbox"}
            aria-checked=${t?"true":"false"}
            tabindex="-1"
            @click=${()=>this.select(e.value)}
          >
            ${t?re`<agys-icon class="check" name="check" size="sm"></agys-icon>`:re`<span></span>`}
            <span class="label">${e.label}</span>
            <span class="count">${e.count}</span>
          </button>
        `}default:return e}}};ie.styles=Ga`
    :host {
      position: relative;
      display: inline-block;
      min-width: 0;
    }
    .picker-label {
      font-weight: 600;
    }
    .picker-count,
    .count {
      color: var(--agys-ink-soft);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
    }
    .menu {
      position: absolute;
      top: calc(100% + var(--agys-space-1));
      left: 0;
      z-index: 20;
      display: flex;
      flex-direction: column;
      box-sizing: border-box;
      min-width: max(100%, 200px);
      padding: var(--agys-space-1);
      border-radius: var(--agys-radius-md);
      background: var(--agys-paper);
      box-shadow: var(--agys-lift-2);
    }
    .option {
      display: grid;
      grid-template-columns: var(--agys-space-4) minmax(0, 1fr) auto;
      align-items: center;
      column-gap: var(--agys-space-2);
      min-height: var(--agys-control-h);
      box-sizing: border-box;
      padding: var(--agys-space-1) var(--agys-space-2);
      border: none;
      border-radius: var(--agys-radius-sm);
      background: none;
      color: var(--agys-ink);
      font: inherit;
      font-family: var(--agys-font);
      font-size: 12px;
      text-align: left;
      cursor: pointer;
    }
    .option:hover,
    .option:focus-visible {
      background: var(--agys-hover);
    }
    .option:active {
      background: var(--agys-pressed);
    }
    .option:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }
    .menu.align-end {
      left: auto;
      right: 0;
    }
    .option[role='menuitemradio'][aria-checked='true'] .label {
      font-weight: 600;
    }
    .divider {
      height: 1px;
      margin: var(--agys-space-1) 0;
      background: var(--agys-rule);
    }
    .check {
      justify-self: center;
      color: var(--agys-accent-ink);
    }
  `,h([cn({type:String})],ie.prototype,"label",2),h([cn({attribute:!1})],ie.prototype,"trigger",2),h([cn({attribute:!1})],ie.prototype,"items",2),h([Ja()],ie.prototype,"open",2),ie=h([Xa("citations-menu")],ie);var ao=["all",...Object.values(be)],oo=["all",...Je],_r="hide-reviewed",so={kind:"icon",icon:"more_vert"},me=class extends eo{constructor(){super(...arguments);this.dispatchUpdate=()=>{};this.stepNotice={kind:"none"}}get isClaims(){return this.state?.activeTab==="CLAIMS"}updated(e){if(e.has("stepNotice")){let t=this.renderRoot.querySelector("agys-status");this.stepNotice.kind==="wrapped"?t?.show(`Back to the ${this.stepNotice.to} item.`):t?.clear()}}step(e){this.dispatchEvent(new CustomEvent("citations-step",{detail:{direction:e}}))}handleTabChange(e){this.dispatchUpdate({activeTab:e.target.value})}render(){let e=this.state;return e?Pe`
      <div class="tab-row">
        <agys-tabs
          aria-label="Audit views"
          .value=${e.activeTab}
          @change=${this.handleTabChange}
        >
          <agys-tab id="bib-tab-btn" value=${"BIBLIOGRAPHY"}>
            References
          </agys-tab>
          <agys-tab id="claims-tab-btn" value=${"CLAIMS"}>
            Claims
          </agys-tab>
        </agys-tabs>
        ${this.renderMoreMenu()}
      </div>
      <div class="tools">
        ${this.renderFilter(e)}
        ${this.renderProgress(e)}
        <agys-status class="step-notice"></agys-status>
        ${this.renderStepper(e)}
      </div>
    `:Pe``}renderFilter(e){return this.isClaims?this.renderFilterMenu(e,{filters:oo,current:e.claimFilter,label:t=>t==="all"?"All":de(t).label,count:t=>ur(e,t),patch:t=>({claimFilter:t})}):this.renderFilterMenu(e,{filters:ao,current:e.referenceFilter,label:t=>t==="all"?"All":Ze(t).label,count:t=>dr(e,t),patch:t=>({referenceFilter:t})})}renderFilterMenu(e,t){let i=l=>({value:l,label:t.label(l),count:t.count(l)}),a={kind:"picker",checked:i(t.current)},o=[...t.filters.map(l=>({kind:"radio",...i(l)})),{kind:"divider"},{kind:"checkbox",value:_r,label:"Hide reviewed",count:pr(e),checked:e.hideReviewed}];return Pe`
      <citations-menu
        class="filter"
        label="Show"
        .trigger=${a}
        .items=${o}
        @menu-select=${l=>{let s=l.detail.value;this.dispatchUpdate(s===_r?{hideReviewed:!e.hideReviewed}:t.patch(s))}}
      ></citations-menu>
    `}renderProgress(e){let{reviewed:t,total:i}=Jt(e);return t===0?to:Pe`
      <span class="progress">${t} of ${i} reviewed</span>
    `}renderMoreMenu(){let t=[{kind:"action",value:"mark-fine-reviewed",label:`Mark all ${this.isClaims?"supported":"correct"} as reviewed`},{kind:"divider"},{kind:"action",value:"clear-reviewed",label:"Clear reviewed marks"}];return Pe`
      <citations-menu
        class="more"
        label="More"
        .trigger=${so}
        .items=${t}
        @menu-select=${i=>this.selectMore(i.detail.value)}
      ></citations-menu>
    `}selectMore(e){if(this.state)switch(e){case"mark-fine-reviewed":this.dispatchUpdate({reviewed:or(this.state)});break;case"clear-reviewed":this.dispatchUpdate({reviewed:sr(this.state)});break;default:return e}}renderStepper(e){let{selections:t,current:i}=ot(e),a=t.length,o=this.isClaims?"claim":"reference";return Pe`
      <div class="stepper" role="group" aria-label="Step through ${o}s">
        <span class="position" aria-live="polite">
          ${i.kind==="at"?i.index+1:"\u2013"} of ${a}
        </span>
        <agys-button
          class="step-prev"
          variant="ghost"
          icon-only
          leading-icon="keyboard_arrow_up"
          label="Previous ${o}"
          tooltip="Previous (K)"
          ?disabled=${a===0}
          @click=${()=>this.step(-1)}
        ></agys-button>
        <agys-button
          class="step-next"
          variant="ghost"
          icon-only
          leading-icon="keyboard_arrow_down"
          label="Next ${o}"
          tooltip="Next (J)"
          ?disabled=${a===0}
          @click=${()=>this.step(1)}
        ></agys-button>
      </div>
    `}};me.styles=Za`
    :host {
      display: block;
      background: var(--agys-canvas);
      font-family: var(--agys-font);
      color: var(--agys-ink);
    }
    /* The tabs sit at the top, with the active tab's underline on the row's
       bottom rule. */
    .tab-row {
      display: flex;
      align-items: center;
      gap: var(--agys-space-1);
      padding: var(--agys-space-1) var(--agys-space-2) 0 var(--agys-space-1);
      border-bottom: 1px solid var(--agys-rule);
    }
    .tab-row agys-tabs {
      flex: 1;
      margin-bottom: -1px;
    }
    .tools {
      display: flex;
      align-items: center;
      gap: var(--agys-space-2);
      padding: var(--agys-space-2) var(--agys-space-3) var(--agys-space-1);
    }
    .progress {
      color: var(--agys-ink-soft);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .step-notice {
      flex: 1;
    }
    /* The position and the two step buttons sit on one sunken field. */
    .stepper {
      display: inline-flex;
      align-items: center;
      flex: none;
      height: var(--agys-control-h);
      padding-left: var(--agys-space-2);
      border-radius: var(--agys-radius-sm);
      background: var(--agys-sunken);
      white-space: nowrap;
    }
    .position {
      padding-right: var(--agys-space-1);
      color: var(--agys-ink-soft);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
    }
  `,h([Dr({context:K,subscribe:!0}),io()],me.prototype,"state",2),h([Dr({context:W})],me.prototype,"dispatchUpdate",2),h([ro({attribute:!1})],me.prototype,"stepNotice",2),me=h([no("citations-header")],me);import{css as Ro,html as ze,LitElement as Mo,nothing as Wr}from"lit";import{customElement as Io,property as ae,state as Po}from"lit/decorators.js";import{sanitizeHtmlAssertUnchanged as Ao}from"safevalues";import{setElementInnerHtml as $o}from"safevalues/dom";var lo=40,Br=/\b(?:1[6-9]|20)\d{2}[a-z]?\b/i,co=[Br,/\b(?:doi|journal|proc)\b|\b(?:pp|vol)\.|arxiv|https?:/i,/\b\d+\s?(?:-|–|—|--)\s?\d+\b(?!\s*%)/],uo=/\([^()]+\)/gu,po=/\p{L}{3}/u,Or=new Set(["reference","references","reference and notes","references and notes","bibliography","works cited","literature cited","cited literature","reference list","sources"]),ho=/^(?:full|cited|selected|supplementary|additional) /,fo=new Set(["method","methods","acknowledgement","acknowledgements","acknowledgment","acknowledgments","author contributions","competing interests","data availability","code availability"]),mo=/^(?:appendix|appendices|supplementary(?: (?:material|information|figures?|tables?|notes?))?|extended data)(?: [a-z\d]+)?(?: ?[:.–—-] ?\S.*)?$/,go=/^\s*(?:page\s*)?\d{1,4}(?:\s*(?:of|\/)\s*\d{1,4})?\s*$/iu,bo=/^\s*(?:(?:\[(\d{1,3})\]|\((\d{1,3})\)|(\d{1,3})[.)])(?=[\s\u200b]|\p{Lu}|$))/u,Fr=/^\s*[•●▪◦‣∙*–—-](?=[\s\u200b])/u;function Hr(n){let r=[],e=null,t=null,i=!1,a=!1;for(let s=0;s<n.length;s++){let c=n[s],d=!c.str.trim();if(e&&!d&&e.text.length>0&&t&&yo(t,i,c,e.y,e.size,e.right)&&(e=null),e||(e={firstSpan:s,lastSpan:s,text:"",size:0},r.push(e),t=null,a=!1),e.lastSpan=s,c.eol&&(i=!0),d){c.str.length>0&&(a=!0);continue}let u=c.str.trim(),p=Math.max(e.size,c.height??0),m=a||t!==null&&/\s$/.test(t.str)||/^\s/.test(c.str);e.text=vo(e.text,u,m,e.right,c.x,p),t=c,i=!!c.eol,a=!1,e.left??=c.x,e.right=c.x!==void 0&&c.width!==void 0&&c.width>0?c.x+c.width:void 0,e.y??=c.y,e.size=p}let o=[];for(let s=1;s<r.length;s++){let c=r[s-1],d=r[s];if(c.y===void 0||d.y===void 0)continue;let u=c.y-d.y,p=Math.max(c.size,d.size);p>0&&u>=p*.5&&u<p*4&&o.push(u)}let l=Le(o,.25);return r.map((s,c)=>{let d=r[c-1],u=!1;if(d?.y!==void 0&&s.y!==void 0){let p=d.y-s.y,m=Math.min(d.size,s.size),f=Math.max(d.size,s.size);u=l!==void 0&&p>l*1.45||m>0&&Math.abs(d.size-s.size)>f*.25}return{text:s.text,firstSpan:s.firstSpan,lastSpan:s.lastSpan,...s.left!==void 0?{left:s.left}:{},...s.size>0?{size:s.size}:{},breakBefore:u}})}function vo(n,r,e,t,i,a){return n?e?`${n} ${r}`:/^[,.;:)\]]/.test(r)||/[(\[]$/.test(n)?`${n}${r}`:t!==void 0&&i!==void 0?i-t>=(a||10)*.15?`${n} ${r}`:`${n}${r}`:`${n} ${r}`:r}function Vr(n,r=new Set){let e=xo(n,r),t=dn([e]);if(!t.hasEntries)return null;let i=[],a=[],o=0;for(let s of t.entries){let c=e[s[0].line].start,d=e[s[s.length-1].line].end,u=n.slice(c,d);i.push({bibStart:o,bibEnd:o+u.length,origStart:c,origEnd:d}),a.push(u),o+=u.length+2}let l=new Ce(a.join(`

`));return s=>{let c=l.find(s);if(!c)return null;let d=null,u=0;for(let p of i){let m=Math.min(c.end,p.bibEnd)-Math.max(c.start,p.bibStart);m>u&&(u=m,d=p)}return d?{start:d.origStart,end:d.origEnd}:null}}function dn(n){let r=[];for(let o=0;o<n.length;o++){let l=n[o];for(let s=0;s<l.length;s++)r.push({...l[s],page:o,line:s,furniture:!1})}wo(n.length,r);let e=r.filter(o=>!o.furniture),i=So(e).flatMap(ko).filter(o=>o.length<=lo).map(o=>o.map(l=>({page:l.page,line:l.line}))),a=new Map;for(let o=0;o<i.length;o++)for(let l of i[o])a.set(`${l.page}:${l.line}`,o);return{hasEntries:i.length>0,entries:i,entryFor(o){let l=new Map,s=-1,c=0;for(let d of o){let u=a.get(`${d.page}:${d.line}`);if(u===void 0)continue;let p=(l.get(u)??0)+1;l.set(u,p),(p>c||p===c&&u<s)&&(c=p,s=u)}return s>=0?i[s]:null}}}function yo(n,r,e,t,i,a){if(r)return!0;let o=Math.max(i,e.height??0,1);return t!==void 0&&e.y!==void 0?Math.abs(e.y-t)>o*.5||e.x!==void 0&&n.x!==void 0&&e.x<n.x-o?!0:e.x!==void 0&&a!==void 0?e.x-a>o*4:!1:n.eol===void 0}function xo(n,r){let e=[],t=0,i=!1,a=o=>{let l=n.slice(t,o),s=l.length-l.trimStart().length,c=l.trim();if(!c){i=e.length>0;return}let d=t+s,u=!1;for(let p=t;p<=d;p++)r.has(p)&&(u=!0);e.push({text:c,start:d,end:d+c.length,breakBefore:i||u}),i=!1};for(let o=0;o<n.length;o++)n[o]===`
`?(a(o),t=o+1):o>t&&r.has(o)&&(a(o),t=o);return a(n.length),e}function Ae(n){let r=n.replace(uo,e=>{let t=po.exec(e);return t&&Br.test(e.slice(t.index+3))?" ":e});return co.some(e=>e.test(r))}function qr(n){return n.trim().replace(/\s+/g," ").replace(/^[\dIVXivx]+(?:\. ?| )/,"").replace(/ ?:$/,"").toLowerCase()}function $e(n){let r=qr(n);return Or.has(r)||Or.has(r.replace(ho,""))}function jr(n){if(/^\s*\p{Ll}/u.test(n)||Ae(n))return!1;let r=qr(n);return fo.has(r)||mo.test(r)}function wo(n,r){for(let f of r)f.furniture=!f.text.trim()||/^\s*\d{1,4}\s*$/.test(f.text);if(n<=1)return;let e=Array.from({length:n},()=>[]);for(let f of r)f.furniture||e[f.page].push(f);let t=f=>{let g=f.replace(/\s+/g," ").trim().toLowerCase();return Ae(f)?g:g.replace(/\d+/g,"#")},i=e.map(f=>f.slice(0,Math.min(2,f.length))),a=e.map(f=>f.length<=2?[]:f.slice(Math.max(2,f.length-2))),o=f=>{let g=new Map;for(let v of f)for(let b of new Set(v.map(y=>t(y.text))))g.set(b,(g.get(b)??0)+1);return g},l=o(i),s=o(a),c=Le(r.flatMap(f=>!f.furniture&&f.size!==void 0?[f.size]:[]),.5),d=f=>c!==void 0&&f.size!==void 0&&f.size>c*1.15,u=(f,g)=>$e(f[g].text)&&f.slice(g+1,g+7).some(v=>!$e(v.text)&&Ae(v.text)),p=f=>jr(f.text)||!Ae(f.text)&&d(f)&&(f.line===0||!!f.breakBefore),m=(f,g,v)=>{let b=!1;for(let y=0;y<f.length;y++){for(let S=0;S<f[y].length;S++){let k=f[y][S];if(go.test(k.text)){k.furniture=!0;continue}if(d(k)){v&&(u(e[y],S)?b=!0:b&&p(k)&&(b=!1));continue}if(v&&b&&$e(k.text)){k.furniture=!0;continue}if(k.text.length<90&&(g.get(t(k.text))??0)>=2){if(v&&!b&&u(e[y],S)){b=!0;continue}k.furniture=!0;continue}v&&(u(e[y],S)?b=!0:b&&p(k)&&(b=!1))}if(v)for(let S=f[y].length;S<e[y].length;S++)u(e[y],S)?b=!0:b&&p(e[y][S])&&(b=!1)}};m(i,l,!0),m(a,s,!1)}function So(n){let r=[],e=Le(n.map(a=>a.size).filter(a=>a!==void 0),.5),t=a=>jr(a.text)||!Ae(a.text)&&e!==void 0&&a.size!==void 0&&a.size>e*1.15&&(a.line===0||!!a.breakBefore),i=0;for(;i<n.length;){if(!$e(n[i].text)){i++;continue}if(!n.slice(i+1,i+7).some(l=>!$e(l.text)&&Ae(l.text))){i++;continue}let o=i+1;for(;o<n.length&&!$e(n[o].text)&&!t(n[o]);)o++;o>i+1&&r.push(n.slice(i+1,o)),i=o}return r}function ko(n){if(n.length===0)return[];let{isStart:r,stopOnOutdent:e}=Eo(n),t=[],i=null;for(let a of n){let o=r(a);e&&!o&&i&&a.page===i[0].page&&Kr(i[0],a)&&(i=null),o?(i=[a],t.push(i)):i&&i.push(a)}return t}function Eo(n){let r=To(n),e=new Map;for(let s of n){let c=bo.exec(s.text);if(!c)continue;let d=r.get(s.page);if(s.left!==void 0&&d&&d.length>0){let f=s.size??10,g=d[0];for(let b of d)s.left>=b-f*.35&&(g=b);let v=s.left-g;if(v>f*1.2&&v<f*6)continue}let u,p;c[1]!==void 0?(u="bracket",p=Number(c[1])):c[2]!==void 0?(u="paren",p=Number(c[2])):(u=c[0].trimEnd().endsWith(")")?"rparen":"dot",p=Number(c[3]));let m=e.get(u)??[];m.push({line:s,num:p}),e.set(u,m)}let t=null;for(let s of e.values()){if(n.length===1&&s.length===1)return{isStart:p=>p===s[0].line,stopOnOutdent:!1};let c=new Map,d=[],u=null;for(let p=0;p<s.length;p++){let m=null;for(let v=1;v<=3;v++){let b=c.get(s[p].num-v);b&&(!m||b.len>m.len)&&(m=b)}let f=m?m.len+1:1;d[p]=m?m.idx:-1;let g=c.get(s[p].num);(!g||f>g.len)&&c.set(s[p].num,{len:f,idx:p}),(!u||f>u.len)&&(u={len:f,idx:p})}if(u&&u.len>=2&&u.len>=s.length*.5&&u.len>=n.length*.08&&(!t||u.len>t.size)){let p=new Set;for(let m=u.idx;m>=0;m=d[m])p.add(s[m].line);t=p}}if(t){let s=t;return{isStart:c=>s.has(c),stopOnOutdent:!1}}let i=n.filter(s=>Fr.test(s.text));if(i.length>=2&&i.length>=n.length*.15){let s=Le(i.map(c=>c.left).filter(c=>c!==void 0),.5);return{isStart:c=>Fr.test(c.text)&&(s===void 0||c.left===void 0||!Kr(c,{text:"",left:s,size:c.size})),stopOnOutdent:!0}}let a=[],o=[];for(let s of n){let c=r.get(s.page);if(s.left===void 0||!c||c.length===0)continue;let d=s.size??10,u=c[0];for(let m of c)s.left>=m-d*.35&&(u=m);let p=s.left-u;Math.abs(p)<=d*.35?a.push(s):p>d*.35&&p<d*6&&o.push(s)}if(a.length>=2&&o.length>=1&&(n.length<=6||o.length>=n.length*.15)){let s=new Set(a);return{isStart:c=>s.has(c),stopOnOutdent:!0}}let l=n.slice(1).filter(s=>s.breakBefore).length;return l>=1&&(n.length<=6||l>=2&&l>=n.length*.15)?{isStart:s=>s===n[0]||!!s.breakBefore,stopOnOutdent:!0}:{isStart:n.length===1?s=>s===n[0]:()=>!1,stopOnOutdent:!0}}function Kr(n,r){if(r.left===void 0||n.left===void 0)return!1;let e=r.size??n.size??10,t=n.left-r.left;return t>e*.35&&t<e*6}function zr(n){let r=Le(n.map(s=>s.size).filter(s=>s!==void 0),.5)??10,e=n.map(s=>s.left).sort((s,c)=>s-c),t=[];for(let s=0;s<e.length;){let c=s+1;for(;c<e.length&&e[c]-e[s]<=r*.35;)c++;t.push({x:Math.round(e[Math.floor((s+c-1)/2)]),count:c-s}),s=c}let i=[...t].sort((s,c)=>c.count-s.count||s.x-c.x),a=[];for(let s of i){let c=null,d=1/0;for(let u of a){let p=Math.abs(s.x-u.anchor);p<=r*6&&p<d&&(c=u,d=p)}c?(c.bins.push(s),c.total+=s.count):a.push({anchor:s.x,bins:[s],total:s.count})}let l=Math.max(...a.map(s=>s.total))>=2?2:1;return{size:r,clusters:a.filter(s=>s.total>=l)}}function Ur(n,r,e=[]){let t=[];for(let a of r){let o=a.total>=4?2:1,l=a.bins.filter(s=>s.count>=o).sort((s,c)=>s.x-c.x);l.length>=2&&l[1].x-l[0].x>n*.35&&t.push(l[1].x-l[0].x)}let i=Le(t,.5);return r.map(a=>{let o=a.total>=4?2:1,l=a.bins.filter(u=>u.count>=o||e.some(p=>Math.abs(u.x-p)<=n*.35)),s=[...l.length>0?l:a.bins].sort((u,p)=>u.x-p.x),c=s[0].x;if(s[s.length-1].x-c<=n*.35){if(i!==void 0){let p=a.bins.find(m=>Math.abs(c-m.x-i)<=n*.5);p&&(c=p.x)}let u;for(let p of e)c-p>n*.35&&c-p<n*6&&(u=p);if(u!==void 0)return u}return c}).sort((a,o)=>a-o)}function To(n){let r=[],e=new Map;for(let o of n){if(o.left===void 0)continue;let l={left:o.left,size:o.size};r.push(l);let s=e.get(o.page)??[];s.push(l),e.set(o.page,s)}let t=new Map;if(r.length===0)return t;let i=zr(r),a=Ur(i.size,i.clusters);if(e.size===1){let[o]=e.keys();return t.set(o,a),t}for(let[o,l]of e){let{size:s,clusters:c}=zr(l);t.set(o,Ur(s,c,a))}return t}function Le(n,r){if(n.length===0)return;let e=[...n].sort((t,i)=>t-i);return e[Math.floor((e.length-1)*r)]}function Co(n,r){let e=r.top>=n.top&&r.bottom<=n.bottom||r.height>n.height&&r.bottom>n.top&&r.top<n.bottom,t=r.left>=n.left&&r.right<=n.right||r.width>n.width&&r.right>n.left&&r.left<n.right;return e&&t}function gt(n,r){Co(r.getBoundingClientRect(),n.getBoundingClientRect())||n.scrollIntoView({behavior:"smooth",block:"center",inline:"nearest"})}async function bt(n,r,e,t){let i=[],a=performance.now();for(let o of r){if(e())return;i.push({quote:o,match:n(o)}),performance.now()-a>=50&&(t(i,!1),i=[],await new Promise(l=>setTimeout(l,0)),a=performance.now())}e()||t(i,!0)}var Lo="p, li, h1, h2, h3, h4, h5, h6, blockquote, pre, td, th, dt, dd";function Gr(n){let r=n.getAttribute("data-hl")??"";return r?r.split(" ").map(Number):[]}var D=class extends Mo{constructor(){super(...arguments);this.content="";this.activeQuote="";this.highlights=[];this.sourceLabel="Manuscript (Markdown)";this.showBackButton=!1;this.searchTriggerId=0;this.searchMode="manuscript";this.searchingMessage="";this.wholeEntries=!1;this.searching=!1;this.searchSeq=0;this.quoteIndex=null;this.entryIndex=null;this.markedHighlights=[];this.revealPending=!1;this.parserInstance=null}handleBack(){this.dispatchEvent(new CustomEvent("back-to-manuscript",{bubbles:!0,composed:!0}))}get md(){if(this.parserInstance)return this.parserInstance;let e=window.markdownit;return e?(this.parserInstance=new e({html:!1,linkify:!0,breaks:!0}),this.parserInstance):null}connectedCallback(){super.connectedCallback(),this.hasUpdated&&this.locate()}disconnectedCallback(){super.disconnectedCallback(),this.searchSeq++,this.searching=!1}updated(e){if(e.has("content")){this.markedHighlights=[],this.entryIndex=null,this.scroller&&(this.scroller.scrollTop=0);let t=this.bodyContainer;t&&$o(t,Ao(this.renderMarkdown(this.content||"")))}(e.has("content")||e.has("searchTriggerId"))&&(this.revealPending=!0),e.has("content")||e.has("highlights")||e.has("wholeEntries")?this.locate():(e.has("activeQuote")||e.has("searchTriggerId"))&&(this.styleMarks(),this.searching||this.answerReveal())}renderMarkdown(e){let t=this.md;return t?t.render(e):e.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/\n/g,`<br>
`)}get bodyContainer(){return this.renderRoot?.querySelector("#markdown-body")}get scroller(){return this.renderRoot.querySelector(".viewer-container")}clearHighlights(){let e=this.bodyContainer;if(!e)return;let t=e.querySelectorAll("mark.evidence-highlight");for(let i of Array.from(t))i.replaceWith(...Array.from(i.childNodes));e.normalize()}collectTextNodes(e){let t=document.createTreeWalker(e,NodeFilter.SHOW_TEXT),i=[],a=t.nextNode();for(;a;)i.push(a),a=t.nextNode();return i}finderFor(e){if(this.quoteIndex?.text!==e&&(this.quoteIndex=new Ce(e)),!this.wholeEntries){let i=this.quoteIndex;return a=>i.find(a)}this.entryIndex?.text!==e&&(this.entryIndex={text:e,find:Vr(e,this.blockStarts())});let t=this.quoteIndex;return this.entryIndex.find??(i=>t.find(i))}async locate(){let e=++this.searchSeq,t=this.highlights,i=this.bodyContainer?.textContent??"";if(!i.trim()){this.quoteIndex=null,this.entryIndex=null,this.revealPending=!1,this.fireLocated(t.map(s=>s.quote),!0),this.searching=!1;return}this.searching=!0;let a=new Map,o=st(this.activeQuote,t),l=this.finderFor(i);await bt(l,o,()=>this.searchSeq!==e,s=>{for(let{quote:c,match:d}of s)a.set(c,d)}),this.searchSeq===e&&(this.wrapMarks(t,a),this.styleMarks(),this.searching=!1,this.fireLocated(t.filter(s=>!a.get(s.quote)).map(s=>s.quote)),this.answerReveal())}blockStarts(){let e=new Set,t=this.bodyContainer;if(!t)return e;let i=0,a=null;for(let o of this.collectTextNodes(t)){let l=o.parentElement?.closest(Lo)??null;l!==a&&o.data.trim()&&(l&&e.add(i+o.data.search(/\S/)),a=l),i+=o.length}return e}fireLocated(e,t=!1){this.dispatchEvent(new CustomEvent("highlights-located",{detail:{notFound:e,noText:t},bubbles:!0,composed:!0}))}answerReveal(){if(!this.revealPending)return;this.revealPending=!1;let e=this.quoteIndex;if(!this.activeQuote||!e)return;if(!this.finderFor(e.text)(this.activeQuote)){this.dispatchEvent(new CustomEvent("search-no-matches",{bubbles:!0,composed:!0}));return}let t=this.bodyContainer?.querySelector("mark.evidence-highlight.active"),i=this.scroller;t&&i&&gt(t,i)}wrapMarks(e,t){let i=this.bodyContainer;if(!i)return;this.clearHighlights();let a=[],o=0;for(let c of this.collectTextNodes(i))a.push({node:c,start:o,end:o+c.length}),o+=c.length;let l=e.flatMap((c,d)=>{let u=t.get(c.quote);return u?[{id:d,start:u.start,end:u.end}]:[]}),s=lr(l);for(let c=s.length-1;c>=0;c--){let{start:d,end:u,ids:p}=s[c];for(let m=a.length-1;m>=0;m--){let{node:f,start:g,end:v}=a[m];if(g>=u)continue;if(v<=d)break;let b=Math.max(d,g)-g,y=Math.min(u,v)-g;if(b>=y)continue;let S=f.data.slice(b,y);if(!S.trim()&&/[\r\n]/.test(S))continue;y<f.length&&f.splitText(y);let k=b>0?f.splitText(b):f,C=document.createElement("mark");C.className="evidence-highlight",C.dataset.hl=p.join(" "),k.replaceWith(C),C.append(k)}}this.markedHighlights=e}styleMarks(){let e=this.markedHighlights,t=e.findIndex(i=>i.quote===this.activeQuote);for(let i of this.bodyContainer?.querySelectorAll("mark.evidence-highlight")??[]){let a=Gr(i),o=t!==-1&&a.includes(t),l=o?t:Fe(a,e);l!==null&&(i.className=`evidence-highlight tone-${e[l].tone}${o?" active":""}`)}}onBodyClick(e){if(this.searchMode!=="manuscript")return;let t=e.target instanceof Element?e.target.closest("mark.evidence-highlight"):null,i=t?Fe(Gr(t),this.markedHighlights):null;i!==null&&(this.revealPending=!1,this.dispatchEvent(new CustomEvent("highlight-click",{detail:{quote:this.markedHighlights[i].quote},bubbles:!0,composed:!0})))}render(){return ze`
      <div class="toolbar">
        <div class="toolbar-left">
          ${this.showBackButton?ze`
            <agys-button
              class="back-btn"
              variant="primary"
              leading-icon="arrow_back"
              @click=${this.handleBack}
              tooltip="Return to manuscript"
            >
              Back to manuscript
            </agys-button>
          `:Wr}
          <span class="source-badge">${this.sourceLabel}</span>
          <div class="searching-indicator" role="status" aria-live="polite">
            ${this.searching?ze`
                  <span class="mini-spinner" aria-hidden="true"></span>
                  <span>${this.searchingMessage}</span>
                `:Wr}
          </div>
        </div>
      </div>
      <div
        class="viewer-container"
        tabindex="0"
        role="region"
        aria-label="Source text"
      >
        ${this.content?ze`
              <div
                class="markdown-body ${this.searchMode==="manuscript"?"clickable":""}"
                id="markdown-body"
                @click=${this.onBodyClick}
              ></div>
            `:ze`<div class="empty-state">No manuscript loaded.</div>`}
      </div>
    `}};D.styles=Ro`
    :host {
      /* Fill of the selected claim's mark: stronger than -soft so it stands out. */
      --cit-mark-ok-strong: color-mix(in srgb, var(--agys-ok) 30%, transparent);
      --cit-mark-warn-strong: color-mix(in srgb, var(--agys-warn) 30%, transparent);
      --cit-mark-neutral-strong: color-mix(in srgb, var(--agys-ink-soft) 24%, transparent);
      --cit-mark-bad-strong: color-mix(in srgb, var(--agys-bad) 30%, transparent);
      /* Corner of a highlight on a line of text; --agys-radius-sm (6px) would
         round a one-line mark into a pill. */
      --cit-hl-radius: 2px;
      display: flex;
      flex-direction: column;
      height: 100%;
      background: var(--agys-canvas);
      font-family: var(--agys-font);
      overflow: hidden;
      position: relative;
    }
    .toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-height: calc(var(--agys-control-h) + 8px);
      box-sizing: border-box;
      padding: 4px 12px;
      background: var(--agys-sunken);
      font-size: 12px;
      flex-shrink: 0;
    }
    /* Wraps the badge under Back to manuscript (which doesn't wrap) when the
       pane is narrow. */
    .toolbar-left {
      display: flex;
      flex: 1 1 auto;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px 8px;
      min-width: 0;
    }
    .source-badge {
      min-width: 0;
      overflow-wrap: anywhere;
      font-size: 11px;
      font-weight: 600;
      color: var(--agys-ink-soft);
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--agys-paper);
    }
    .viewer-container {
      flex: 1;
      overflow-y: auto;
      padding: 20px 24px;
      background: var(--cit-viewer-bg);
      position: relative;
    }
    .viewer-container:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }
    .markdown-body {
      max-width: var(--cit-read-max);
      margin: 0 auto;
      line-height: 1.6;
      font-size: 13.5px;
      color: var(--agys-ink);
    }
    .markdown-body h1,
    .markdown-body h2,
    .markdown-body h3,
    .markdown-body h4 {
      margin-top: 1.4em;
      margin-bottom: 0.6em;
      font-weight: 600;
      color: var(--agys-ink);
    }
    .markdown-body h1 { font-size: 1.5em; }
    .markdown-body h2 { font-size: 1.3em; }
    .markdown-body h3 { font-size: 1.1em; }
    .markdown-body p { margin: 0.8em 0; }
    .markdown-body ul,
    .markdown-body ol {
      margin: 0.8em 0;
      padding-left: 24px;
    }
    .markdown-body li {
      margin: 0.3em 0;
    }
    .markdown-body blockquote {
      margin: 0.8em 0;
      padding: 4px 12px;
      background: var(--agys-sunken);
      border-radius: var(--agys-radius-sm);
    }
    .markdown-body code {
      font-family: monospace;
      font-size: 0.9em;
      padding: 2px 4px;
      background: var(--agys-sunken);
      border-radius: 3px;
    }
    .markdown-body pre {
      background: var(--agys-sunken);
      padding: 10px;
      border-radius: 4px;
      overflow-x: auto;
    }
    .markdown-body pre code {
      padding: 0;
      background: transparent;
    }

    /* Evidence highlights */
    mark.evidence-highlight {
      border-radius: var(--cit-hl-radius);
      /* Off-grid tweak inside one target (DESIGN.md "Layout and spacing"):
         1px above and below so the tint covers ascenders and descenders. */
      padding: 1px 0;
      color: inherit;
    }
    .clickable mark.evidence-highlight { cursor: pointer; }
    mark.evidence-highlight.tone-supported { background-color: var(--agys-ok-soft); }
    mark.evidence-highlight.tone-needs-attention { background-color: var(--agys-warn-soft); }
    mark.evidence-highlight.tone-unresolved { background-color: var(--agys-sunken); }
    mark.evidence-highlight.tone-unsupported { background-color: var(--agys-bad-soft); }
    mark.evidence-highlight.tone-supported.active {
      background-color: var(--cit-mark-ok-strong);
      border-bottom: 2px solid var(--agys-ok);
    }
    mark.evidence-highlight.tone-needs-attention.active {
      background-color: var(--cit-mark-warn-strong);
      border-bottom: 2px solid var(--agys-warn);
    }
    mark.evidence-highlight.tone-unresolved.active {
      background-color: var(--cit-mark-neutral-strong);
      border-bottom: 2px solid var(--agys-ink-soft);
    }
    mark.evidence-highlight.tone-unsupported.active {
      background-color: var(--cit-mark-bad-strong);
      border-bottom: 2px solid var(--agys-bad);
    }
    .empty-state {
      padding: 32px;
      text-align: center;
      opacity: 0.7;
      font-size: 13px;
    }
    .mini-spinner {
      display: inline-block; width: 12px; height: 12px;
      border: 2px solid var(--agys-rule);
      border-top-color: var(--agys-accent);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .searching-indicator { display: flex; align-items: center; gap: 6px; font-size: 11px; opacity: 0.85; }
  `,h([ae({type:String})],D.prototype,"content",2),h([ae({type:String})],D.prototype,"activeQuote",2),h([ae({attribute:!1})],D.prototype,"highlights",2),h([ae({type:String})],D.prototype,"sourceLabel",2),h([ae({type:Boolean})],D.prototype,"showBackButton",2),h([ae({type:Number})],D.prototype,"searchTriggerId",2),h([ae({type:String})],D.prototype,"searchMode",2),h([ae({type:String})],D.prototype,"searchingMessage",2),h([ae({type:Boolean})],D.prototype,"wholeEntries",2),h([Po()],D.prototype,"searching",2),D=h([Io("citations-markdown-pane")],D);import{css as Ho,html as Be,LitElement as Vo,nothing as St}from"lit";import{customElement as qo,property as oe,state as we}from"lit/decorators.js";import{trustedResourceUrl as jo}from"safevalues";import{createWorker as Ko}from"safevalues/dom";function Ue(n,r){return!(n>0)||!(r>0)?1.3:Math.max(.5,Math.min(1.3,r/n))}function un(){let n=window.devicePixelRatio;return Number.isFinite(n)&&n>0?n:1}function Qr(n,r,e){if(!Number.isFinite(n)||!Number.isFinite(r)||n<=0||r<=0)return{width:1,height:1,transform:void 0};let t=Math.min(e,Math.sqrt(16777216/(n*r))),i=Math.max(1,Math.floor(n*t)),a=Math.max(1,Math.floor(r*t)),o=i/n,l=a/r;return{width:i,height:a,transform:o===1&&l===1?void 0:[o,0,0,l,0,0]}}function pn(n,r,e){return[n[0]*r+n[2]*e+n[4],n[1]*r+n[3]*e+n[5]]}function Yr(n,r){let e=[],t=16;return n.forEach((i,a)=>{let o=i.height*Ue(i.width,r);e.push({page:a+1,top:t,bottom:t+o}),t+=o+12}),e}function Xr(n,r,e,t){let i=e-r,a=s=>s.bottom<r?r-s.bottom:s.top>e?s.top-e:0,o=n.filter(s=>s.bottom>r-i&&s.top<e+i).sort((s,c)=>a(s)-a(c)||s.page-c.page),l=o.filter(s=>a(s)===0).length;return o.slice(0,Math.max(t,l)).map(s=>s.page)}function Jr(n,r,e){let t=null,i=0;for(let a of n){let o=Math.min(e,a.bottom)-Math.max(r,a.top);o>i&&(i=o,t=a.page)}return t}function Zr(n,r){let e=n.find(i=>r<i.bottom+12)??n.at(-1);if(!e)return null;let t=(r-e.top)/Math.max(1,e.bottom-e.top);return{page:e.page,frac:Math.min(1,Math.max(0,t))}}function ei(n,r){let e=n[r.page-1];return e?e.top+r.frac*(e.bottom-e.top):0}function ti(n,r,e,t,i){let a=i(n),o=s=>a>0?i(n.slice(0,s))/a*t:s/Math.max(1,n.length)*t,l=o(r);return{left:l,width:Math.max(0,o(e)-l)}}var No=15,hn=7,vt=3,ni=new Map;function Do(n){let r="",e=[],t=[],i=0;for(let a of n){let o=ni.get(a);o===void 0&&(o=_e(a),ni.set(a,o)),r+=o;for(let l=0;l<o.length;l++)e.push(i),t.push(i+a.length);i+=a.length}return{text:r,start:e,end:t}}function fn(n,r,e,t,i){if(t>=i)return null;let a=n[t],o=n[i-1],l=r[t],s=e[i-1];return a===void 0||o===void 0||l===void 0||s===void 0?null:{startSpan:a,startChar:l,endSpan:o,endChar:s}}function mn(n,r,e){if(r>=e)return null;let t=n[r],i=n[e-1];return!t||!i?null:{startSpan:t.span,startChar:t.startChar,endSpan:i.span,endChar:i.endChar}}function yt(n){let r=new Map;for(let[e,t]of n)t&&r.set(e,t);return r.size>0?r:void 0}function _o(n){let r=[];for(let e=0;e<n.length;e++){let t=n[e];for(let i=0;i<t.length;i++)/\s/.test(t[i])||r.push(e)}return r}function Oo(n){let r=0,e=new Map;for(let t=0;t<n.length;t++){let i=Oe(n[t]);for(let a=0;a<i.length;a++)e.set(r,new Set([t])),r++}return e}function Fo(n,r,e){let t=n.indexOf(r);if(t===-1)return null;let i=t+r.length,a=new Set;for(let o=t;o<i;o++)o<e.length&&a.add(e[o]);return a}function zo(n,r,e){let i=(n.strippedConcat+r.strippedConcat).indexOf(e);if(i===-1)return null;let a=i+e.length,o=n.strippedConcat.length;if(i>=o||a<=o)return null;let l=new Set,s=new Set;for(let u=i;u<a;u++)if(u<o){let p=n.charToSpanMap[u];p!==void 0&&l.add(p)}else{let p=r.charToSpanMap[u-o];p!==void 0&&s.add(p)}if(l.size===0||s.size===0)return null;let c=fn(n.charToSpanMap,n.charStart,n.charEnd,i,o),d=fn(r.charToSpanMap,r.charStart,r.charEnd,0,a-o);return{firstPageSpans:l,secondPageSpans:s,...c?{firstPageEdges:c}:{},...d?{secondPageEdges:d}:{}}}function Uo(n,r,e){if(n.words.length===0||r.words.length===0)return null;let t=[...n.words,...r.words],i=n.words.length,a=at(e,t,i);if(!a||a.startIdx>=i||a.endIdx<=i)return null;let o=new Set,l=new Set;for(let d=a.startIdx;d<a.endIdx;d++){let u=d<i,p=u?n.wordToSpanMap:r.wordToSpanMap,m=u?o:l,f=u?d:d-i,g=p.get(f);if(g)for(let v of g)m.add(v)}if(o.size===0||l.size===0)return null;let s=mn(n.wordEdges,a.startIdx,i),c=mn(r.wordEdges,0,a.endIdx-i);return{firstPageSpans:o,secondPageSpans:l,matchScore:a.score,...s?{firstPageEdges:s}:{},...c?{secondPageEdges:c}:{}}}function ri(n){for(let r of n.querySelectorAll(".hl-rect, .evidence-box"))r.remove()}function ii(n,r,e,{id:t,tone:i,active:a,edges:o,measure:l}){let s=[];for(let d of e){if(d<0||d>=r.length)continue;let u=r[d],p=u.textContent??"",m=d===o?.startSpan?o.startChar:0,f=d===o?.endSpan?o.endChar:p.length,{left:g,width:v}=m===0&&f===p.length||u.dir==="rtl"?{left:0,width:u.offsetWidth}:ti(p,m,f,u.offsetWidth,l?.(d)??(()=>0)),b=u.offsetLeft+g,y=u.offsetTop,S=b+v,k=y+u.offsetHeight,C=document.createElement("div");C.className=`hl-rect tone-${i}${a?" active":""}`,C.dataset.hl=String(t),C.setAttribute("aria-hidden","true"),C.style.left=`${b}px`,C.style.top=`${y}px`,C.style.width=`${v}px`,C.style.height=`${u.offsetHeight}px`,n.appendChild(C);let N=s[s.length-1];!N||k<N.lastTop&&b>N.maxRight?s.push({minLeft:b,minTop:y,maxRight:S,maxBottom:k,lastTop:y}):(N.minLeft=Math.min(N.minLeft,b),N.minTop=Math.min(N.minTop,y),N.maxRight=Math.max(N.maxRight,S),N.maxBottom=Math.max(N.maxBottom,k),N.lastTop=y)}if(!a||s.length===0)return null;let c=null;for(let d of s){let u=document.createElement("div");u.className=`evidence-box tone-${i}`,u.setAttribute("aria-hidden","true"),u.style.left=`${Math.max(0,d.minLeft-vt)}px`,u.style.top=`${Math.max(0,d.minTop-vt)}px`,u.style.width=`${Math.max(0,d.maxRight-d.minLeft+vt*2)}px`,u.style.height=`${Math.max(0,d.maxBottom-d.minTop+vt*2)}px`,n.appendChild(u),c??=u}return c}function ai(n){if(!n.pageMatches||n.initialPage===void 0)return{quote:n.quote,match:null};let r=new Map(Object.entries(n.pageMatches).map(([t,i])=>[Number(t),new Set(i)])),e=n.pageEdges?new Map(Object.entries(n.pageEdges).map(([t,i])=>[Number(t),i])):void 0;return{quote:n.quote,match:{initialPage:n.initialPage,pageMatches:r,...e&&e.size>0?{pageEdges:e}:{}}}}var xt=class n{constructor(){this.pages=new Map;this.bibliography=null}clear(){this.pages.clear(),this.bibliography=null}indexPage(r,e){let t=[],i=new Uint8Array(e.length),a=[],o=[],l=[];for(let m=0;m<e.length;m++){e[m].str.trim()&&(i[m]=1);let f=Do(e[m].str);t.push(f.text);for(let g=0;g<f.text.length;g++)/\s/.test(f.text[g])||(a.push(f.start[g]),o.push(f.end[g]));for(let{start:g,end:v}of it(f.text))l.push({span:m,startChar:f.start[g],endChar:f.end[v-1]})}let s=_o(t),c=Oo(t),d=t.flatMap(m=>Oe(m)),u=t.join("").replace(/\s/g,""),p=Hr(e);this.bibliography=null,this.pages.set(r,{pageNumber:r,spanTexts:t,strippedConcat:u,charToSpanMap:s,wordToSpanMap:c,words:d,wordSet:new Set(d),charStart:new Int32Array(a),charEnd:new Int32Array(o),wordEdges:l,lines:p,spanHasText:i})}searchEntry(r,e=()=>!1){let{pages:t,map:i,bibIndex:a,bibSpanLines:o}=this.getBibliography();if(!i.hasEntries||!a)return this.search(r,e);let l=a.search(r,e);if(!l)return null;let s=new Map(t.map((p,m)=>[p.pageNumber,m])),c=[];for(let[p,m]of l.pageMatches){let f=s.get(p),g=o.get(p);if(!(f===void 0||!g))for(let v of m){let b=g[v];b!==void 0&&c.push({page:f,line:b})}}let d=i.entryFor(c);if(!d)return null;let u=new Map;for(let{page:p,line:m}of d){let f=t[p],{firstSpan:g,lastSpan:v}=f.lines[m],b=u.get(f.pageNumber)??new Set;for(let y=g;y<=v;y++)f.spanHasText[y]&&b.add(y);b.size>0&&u.set(f.pageNumber,b)}if(u.size===0)return null;for(let[p,m]of u)u.set(p,new Set([...m].sort((f,g)=>f-g)));return{initialPage:t[d[0].page].pageNumber,pageMatches:u}}getBibliography(){if(!this.bibliography){let r=[...this.pages.values()].sort((a,o)=>a.pageNumber-o.pageNumber),e=dn(r.map(a=>a.lines)),t=new Map,i=null;if(e.hasEntries){i=new n;let a=new Map;for(let o of e.entries)for(let{page:l,line:s}of o){let c=a.get(l)??new Set;c.add(s),a.set(l,c)}for(let[o,l]of a){let s=r[o],c=[],d=[];for(let u of[...l].sort((p,m)=>p-m)){let{firstSpan:p,lastSpan:m}=s.lines[u];for(let f=p;f<=m;f++)c.push({str:s.spanTexts[f]}),d.push(u)}t.set(s.pageNumber,d),i.indexPage(s.pageNumber,c)}}this.bibliography={pages:r,map:e,bibIndex:i,bibSpanLines:t}}return this.bibliography}search(r,e=()=>!1){if(e())return null;let t=_e(r),i=t.replace(/\s/g,""),a=Oe(t);if(a.length===0)return null;let o=Array.from(this.pages.values()).sort((u,p)=>u.pageNumber-p.pageNumber),l=this.findExactMatch(o,i,e);if(e())return null;if(l)return l;let s=this.scorePages(a,i,e);if(!s||e())return null;let c=this.findBestFuzzyMatch(s,a);if(e())return null;if(c)return c;let d=a.length;for(let u=2;;u*=2){let p=Math.floor(a.length/u),m=!1;if(p<hn)if(d>hn)p=hn,m=!0;else break;let f=a.slice(0,p).join(""),g=this.findExactMatch(o,f,e);if(e())return null;if(g)return g;if(m)break;d=p}return null}scorePageText(r,e,t){if(e.length>No&&r.strippedConcat.includes(e))return 2;if(t.length===0)return 0;let i=0;for(let a of t)r.wordSet.has(a)&&i++;return i/t.length}scorePages(r,e,t){let i=[];for(let[a,o]of this.pages.entries()){if(t())return null;i.push({page:a,score:this.scorePageText(o,e,r)})}return i.sort((a,o)=>o.score-a.score)}collectWordSpans(r,e,t){let i=new Set;for(let a=e;a<t;a++){let o=r.get(a);if(o)for(let l of o)i.add(l)}return i}findExactMatch(r,e,t){if(!e)return null;let i=this.findSinglePageExactMatch(r,e);return t()?null:i||this.findAdjacentPageExactMatch(r,e)}findSinglePageExactMatch(r,e){for(let t of r){let i=t.strippedConcat.indexOf(e);if(i===-1)continue;let a=Fo(t.strippedConcat,e,t.charToSpanMap);if(a&&a.size>0){let o=fn(t.charToSpanMap,t.charStart,t.charEnd,i,i+e.length),l=yt([[t.pageNumber,o]]);return{initialPage:t.pageNumber,pageMatches:new Map([[t.pageNumber,a]]),...l?{pageEdges:l}:{}}}}return null}findAdjacentPageExactMatch(r,e){for(let t=0;t<r.length-1;t++){let i=r[t],a=r[t+1];if(a.pageNumber!==i.pageNumber+1)continue;let o=zo(i,a,e);if(o){let l=yt([[i.pageNumber,o.firstPageEdges],[a.pageNumber,o.secondPageEdges]]);return{initialPage:i.pageNumber,pageMatches:new Map([[i.pageNumber,o.firstPageSpans],[a.pageNumber,o.secondPageSpans]]),...l?{pageEdges:l}:{}}}}return null}matchSinglePageFuzzy(r,e){let t=at(e,r.words);if(!t)return null;let i=this.collectWordSpans(r.wordToSpanMap,t.startIdx,t.endIdx);if(i.size===0)return null;let a=mn(r.wordEdges,t.startIdx,t.endIdx);return{spans:i,edges:a,score:t.score}}checkSinglePageFuzzy(r,e){let t=this.pages.get(r);if(!t)return null;let i=this.matchSinglePageFuzzy(t,e);if(!i)return null;let a=yt([[r,i.edges]]);return{match:{initialPage:r,pageMatches:new Map([[r,i.spans]]),...a?{pageEdges:a}:{}},score:i.score}}checkAdjacentPairFuzzy(r,e,t){let i=this.pages.get(r),a=this.pages.get(e);if(!i||!a)return null;let o=Uo(i,a,t);if(!o)return null;let l=yt([[r,o.firstPageEdges],[e,o.secondPageEdges]]);return{match:{initialPage:r,pageMatches:new Map([[r,o.firstPageSpans],[e,o.secondPageSpans]]),...l?{pageEdges:l}:{}},score:o.matchScore??0}}checkNeighborPairs(r,e,t,i){for(let[a,o]of[[r,r+1],[r-1,r]]){if(a<1||t.has(a))continue;t.add(a);let l=this.checkAdjacentPairFuzzy(a,o,e);l&&l.score>i.score&&(i.score=l.score,i.match=l.match)}}findBestFuzzyMatch(r,e){let t=r.filter(o=>o.score>=.3);if(t.length===0)return null;let i={score:0,match:null},a=new Set;for(let{page:o}of t.slice(0,5)){let l=this.checkSinglePageFuzzy(o,e);if(l&&l.score>i.score&&(i.score=l.score,i.match=l.match),this.checkNeighborPairs(o,e,a,i),i.score>=.95)break}return i.match}};var xe=new Map;function oi(n,r){let e=xe.get(n);for(xe.delete(n),e?.numPages!==r&&(e={url:n,numPages:r,pages:new Map,matches:new Map,entryMatches:new Map}),xe.set(n,e);xe.size>2;)xe.delete(xe.keys().next().value);return e}function si(n){return xe.get(n)??null}function li(n,r){n.pages.set(r.pageNumber,r)}var Wo=1500,Go=8,Qo=150,gn=10,ci=5,Yo=1,Xo=100,di=new WeakMap,kt=null;function He(n,r){return r?n.entryMatches:n.matches}function Jo(n){let r=di.get(n);return r||(r=Zo(n),di.set(n,r)),r}async function Zo(n){let r=new xt;for(let e of n.pages.values())r.indexPage(e.pageNumber,e.items),await new Promise(t=>setTimeout(t,0));return r}async function es(n){return(await Promise.all(Array.from({length:n.numPages},(e,t)=>n.getPage(t+1)))).map(e=>{let{width:t,height:i}=e.getViewport({scale:1});return{width:t,height:i}})}function ts(n){return kt??=document.createElement("canvas").getContext("2d"),r=>kt?(kt.font=`${Xo}px ${n}`,kt.measureText(r).width):0}var T=class extends Vo{constructor(){super(...arguments);this.pdfUrl="";this.activeQuote="";this.highlights=[];this.sourceLabel="Manuscript PDF";this.showBackButton=!1;this.searchTriggerId=0;this.searchMode="manuscript";this.searchingMessage="";this.wholeEntries=!1;this.currentPage=1;this.totalPages=0;this.loading=!1;this.indexing=!1;this.errorMessage="";this.pageSizes=[];this.room=0;this.pdfDoc=null;this.pagesIndexed=!1;this.boxes=[];this.pendingAnchor=null;this.pinnedPage=null;this.mounted=new Map;this.refitTimer=void 0;this.scrollFrame=0;this.resolutionQuery=null;this.loadSeq=0;this.searchSeq=0;this.revealSeq=0;this.worker=null;this.workerReady=!1;this.readyTimer=void 0;this.batch=null;this.revealPending=!1;this.resizeObserver=new ResizeObserver(()=>{clearTimeout(this.refitTimer),this.refitTimer=window.setTimeout(()=>{this.refitTimer=void 0;let e=this.measureRoom();e>0&&e!==this.room?this.room=e:this.syncMounted()},Qo)});this.onResolutionChange=()=>{this.watchResolution();for(let[e,t]of this.mounted)this.redraw(e,t)}}handleBack(){this.dispatchEvent(new CustomEvent("back-to-manuscript",{bubbles:!0,composed:!0}))}connectedCallback(){super.connectedCallback(),this.resizeObserver.observe(this),this.watchResolution(),this.initWorker(),this.hasUpdated&&this.pdfUrl&&this.loadPdf(this.pdfUrl)}disconnectedCallback(){super.disconnectedCallback(),this.loadSeq++,this.cancelBatch(),this.pagesIndexed=!1,this.workerReady=!1,clearTimeout(this.readyTimer),this.readyTimer=void 0,this.resizeObserver.disconnect(),clearTimeout(this.refitTimer),this.refitTimer=void 0,this.scrollFrame&&(cancelAnimationFrame(this.scrollFrame),this.scrollFrame=0),this.unwatchResolution(),this.unmountAll(),this.worker?.terminate(),this.worker=null,this.destroyPdf()}scroller(){return this.renderRoot.querySelector(".viewer-container")}measureRoom(){let e=this.scroller();return e?Math.max(0,e.clientWidth-32):0}cachedDoc(){return this.pdfUrl?si(this.pdfUrl):null}watchResolution(){this.unwatchResolution(),typeof window.matchMedia=="function"&&(this.resolutionQuery=window.matchMedia(`(resolution: ${un()}dppx)`),this.resolutionQuery.addEventListener("change",this.onResolutionChange))}unwatchResolution(){this.resolutionQuery&&(this.resolutionQuery.removeEventListener("change",this.onResolutionChange),this.resolutionQuery=null)}disableWorker(){clearTimeout(this.readyTimer),this.readyTimer=void 0,this.worker?.terminate(),this.worker=null,this.batch&&this.runBatch()}initWorker(){try{this.worker=Ko(jo`/worker.js`),this.worker.onerror=e=>{console.warn("[CitationsPdfPane] Search worker unavailable, using fallback index:",e.message),this.disableWorker()},this.worker.onmessage=e=>{this.handleWorkerMessage(e.data)}}catch(e){console.warn("[CitationsPdfPane] Failed to create worker, using fallback index:",e),this.disableWorker()}}willUpdate(e){if(e.has("room")&&this.boxes.length>0&&!e.has("pageSizes")){let t=this.scroller();this.pendingAnchor=t&&t.clientHeight>0?Zr(this.boxes,t.scrollTop+t.clientHeight/2):null}(e.has("pageSizes")||e.has("room"))&&(this.pinnedPage=null,this.boxes=Yr(this.pageSizes,this.room))}updated(e){if(e.has("room")&&this.boxes.length>0&&!e.has("pageSizes")){let t=this.scroller();t&&this.pendingAnchor&&(t.scrollTop=ei(this.boxes,this.pendingAnchor)-t.clientHeight/2),this.pendingAnchor=null,this.syncMounted();for(let[i,a]of this.mounted)Ue(this.pageSizes[i-1].width,this.room)!==a.scale&&this.redraw(i,a)}if(e.has("searchTriggerId")&&(this.revealPending=!0),e.has("pdfUrl")){this.loadPdf(this.pdfUrl);return}if(!this.pdfUrl||this.errorMessage){e.has("highlights")&&this.reportAllNotFound();return}(e.has("activeQuote")||e.has("searchTriggerId")||e.has("highlights")||e.has("wholeEntries"))&&this.showActive()}startReadyTimer(){this.workerReady||this.readyTimer!==void 0||(this.readyTimer=window.setTimeout(()=>{console.warn("[CitationsPdfPane] Search worker did not start, searching here."),this.disableWorker()},Wo))}handleWorkerMessage(e){if(e.type==="READY"){this.workerReady=!0,clearTimeout(this.readyTimer),this.readyTimer=void 0;return}let t=this.batch;!t||e.searchId!==t.id||(this.storeResults(t,e.results.map(ai)),e.done&&this.finishBatch(t))}cancelBatch(){this.searchSeq++,this.batch=null}reportAllNotFound(){this.fireLocated(this.highlights.map(e=>e.quote),!0)}fireLocated(e,t=!1){this.dispatchEvent(new CustomEvent("highlights-located",{detail:{notFound:e,noText:t},bubbles:!0,composed:!0}))}async destroyPdf(){this.pdfDoc&&(await this.pdfDoc.destroy().catch(()=>{}),this.pdfDoc=null)}async resetPdf(){this.cancelBatch(),this.totalPages=0,this.currentPage=1,this.loading=!1,this.indexing=!1,this.pagesIndexed=!1,this.pinnedPage=null,await this.destroyPdf(),await this.updateComplete}async loadPdf(e){let t=++this.loadSeq;if(this.cancelBatch(),this.revealPending=!0,this.errorMessage="",this.pagesIndexed=!1,this.pinnedPage=null,this.unmountAll(),this.pageSizes=[],this.boxes=[],!e){await this.resetPdf(),this.loadSeq===t&&this.reportAllNotFound();return}this.loading=!0,await this.destroyPdf();try{let i=window.pdfjsLib;if(!i){this.errorMessage="PDF.js library failed to load.",this.loading=!1,this.indexing=!1,this.reportAllNotFound();return}let a=await i.getDocument({url:e}).promise;if(this.loadSeq!==t){await a.destroy().catch(()=>{});return}this.pdfDoc=a,this.totalPages=a.numPages;let o=oi(e,a.numPages);if(o.pageSizes??=await es(a),this.loadSeq!==t||(this.pageSizes=o.pageSizes,this.room=this.measureRoom(),this.loading=!1,this.worker?.postMessage({type:"CLEAR"}),await this.updateComplete,this.loadSeq!==t))return;let l=this.scroller();if(l&&(l.scrollTop=0),this.currentPage=1,this.syncMounted(),await this.indexAllPages(a,o,t),this.loadSeq!==t)return;this.pagesIndexed=!0,this.showActive()}catch(i){if(this.loadSeq!==t)return;let a=i instanceof Error?i.message:String(i);this.errorMessage=`Failed to load PDF: ${a}`,console.error("[CitationsPdfPane] Failed to load PDF:",i),this.loading=!1,this.indexing=!1,this.reportAllNotFound()}}async extractAndIndexPage(e,t,i){let a=i.pages.get(t)?.items;a||(a=(await(await e.getPage(t)).getTextContent()).items.map((s,c)=>({str:s.str,spanIndex:c,x:s.transform[4],y:s.transform[5],width:s.width,height:s.height||Math.hypot(s.transform[2],s.transform[3])||Math.abs(s.transform[0])||gn,...s.hasEOL===void 0?{}:{eol:s.hasEOL}})),li(i,{pageNumber:t,items:a})),this.worker?.postMessage({type:"INDEX_PAGE",pageNumber:t,items:a})}async indexAllPages(e,t,i){this.indexing=!0;for(let a=1;a<=e.numPages;a+=ci){if(this.loadSeq!==i)return;let o=Math.min(a+ci,e.numPages+1),l=Array.from({length:o-a},(s,c)=>a+c);await Promise.all(l.map(s=>this.extractAndIndexPage(e,s,t)))}this.loadSeq===i&&(this.indexing=!1)}onScroll(){this.scrollFrame||(this.scrollFrame=requestAnimationFrame(()=>{this.scrollFrame=0,this.syncMounted()}))}unmountPage(e,t){t.drawId++,t.renderTask?.cancel(),t.renderTask=null,t.canvas.width=0,t.canvas.height=0,t.canvas.remove(),t.textLayer.remove(),this.mounted.delete(e)}unmountAll(){for(let[e,t]of[...this.mounted])this.unmountPage(e,t)}syncMounted(){if(!this.pdfDoc||this.boxes.length===0||this.errorMessage)return;let e=this.scroller();if(!e)return;let t;if(e.clientHeight<=0)t=this.currentPage>=1&&this.currentPage<=this.boxes.length?[this.currentPage]:[];else{let a=e.scrollTop,o=a+e.clientHeight;if(t=Xr(this.boxes,a,o,Go),this.pinnedPage&&Math.abs(a-this.pinnedPage.scrollTop)<=Yo)this.currentPage=this.pinnedPage.page;else{this.pinnedPage=null;let l=Jr(this.boxes,a,o);l!==null&&(this.currentPage=l)}}let i=new Set(t);for(let[a,o]of[...this.mounted])i.has(a)||this.unmountPage(a,o);for(let a of t)this.mounted.has(a)||this.mountPage(a)}mountPage(e){let t=this.renderRoot.querySelector(`.page-wrapper[data-page="${e}"]`);if(!t)return;let i=document.createElement("canvas");i.setAttribute("role","img"),i.setAttribute("aria-label",`PDF page ${e}`);let a=document.createElement("div");a.className="text-layer",t.append(i,a);let o={canvas:i,textLayer:a,renderTask:null,drawId:0,drawn:Promise.resolve(),scale:0};this.mounted.set(e,o),this.redraw(e,o)}redraw(e,t){t.drawn=this.drawPage(e,t)}async drawPage(e,t){let i=this.pdfDoc,a=++t.drawId,o=()=>i!==this.pdfDoc||this.mounted.get(e)!==t||t.drawId!==a;if(t.renderTask?.cancel(),t.renderTask=null,!i)return;let l=null;try{let s=await i.getPage(e);if(o())return;let c=Ue(this.pageSizes[e-1].width,this.room);t.scale=c;let d=s.getViewport({scale:c}),u=Qr(d.width,d.height,un());t.canvas.width=u.width,t.canvas.height=u.height,t.canvas.style.width=`${d.width}px`,t.canvas.style.height=`${d.height}px`,t.textLayer.style.width=`${d.width}px`,t.textLayer.style.height=`${d.height}px`;let p=t.canvas.getContext("2d");if(!p||(l=s.render({canvasContext:p,viewport:d,transform:u.transform}),t.renderTask=l,await l.promise,o()))return;let{items:m,styles:f}=await s.getTextContent();if(o())return;this.populateTextLayer(t.textLayer,m,d,f),this.paintPage(e)}catch(s){if(o())return;s instanceof Error&&s.name==="RenderingCancelledException"||console.error("[CitationsPdfPane] render error:",s)}finally{l&&t.renderTask===l&&(t.renderTask=null)}}populateTextLayer(e,t,i,a){e.textContent="";for(let o of t){let l=this.createTextSpan(o,i);l.dataset.font=o.fontName&&a?.[o.fontName]?.fontFamily||"sans-serif",o.dir==="rtl"&&(l.dir="rtl"),e.appendChild(l)}}createTextSpan(e,t){let i=e.height||Math.abs(e.transform[0])||gn,a=document.createElement("span");a.textContent=e.str;let[o,l]=[e.transform[4],e.transform[5]],s=e.width||gn,[c,d]=pn(t.transform,o,l+i),[u,p]=pn(t.transform,o+s,l);return a.style.left=`${Math.min(c,u)}px`,a.style.top=`${Math.min(d,p)}px`,a.style.width=`${Math.abs(u-c)}px`,a.style.height=`${Math.abs(p-d)}px`,a}paintPage(e){let t=this.mounted.get(e),i=this.cachedDoc();if(!t||!i)return;let a=He(i,this.wholeEntries);ri(t.textLayer);let o=[...t.textLayer.querySelectorAll("span")],l=document.createDocumentFragment();this.highlights.forEach((s,c)=>{let d=a.get(s.quote),u=d?.pageMatches.get(e);!d||!u||ii(l,o,u,{id:c,tone:s.tone,active:s.quote===this.activeQuote,edges:d.pageEdges?.get(e),measure:p=>ts(o[p]?.dataset.font??"sans-serif")})}),t.textLayer.append(l)}paintMountedPages(){for(let e of this.mounted.keys())this.paintPage(e)}onClick(e){if(this.searchMode!=="manuscript")return;let t=e.target instanceof HTMLElement?e.target.closest(".hl-rect"):null,i=t?.parentElement;if(!t||!i)return;let a=new Set([Number(t.getAttribute("data-hl"))]);for(let l of i.querySelectorAll(".hl-rect")){let s=l.getBoundingClientRect();e.clientX>=s.left&&e.clientX<=s.right&&e.clientY>=s.top&&e.clientY<=s.bottom&&a.add(Number(l.getAttribute("data-hl")))}let o=Fe(a,this.highlights);o!==null&&(this.revealPending=!1,this.revealSeq++,this.dispatchEvent(new CustomEvent("highlight-click",{detail:{quote:this.highlights[o].quote},bubbles:!0,composed:!0})))}wantedQuotes(){return st(this.activeQuote,this.highlights)}showActive(){this.paintMountedPages(),this.answerReveal(),this.runBatch()}runBatch(){let e=this.cachedDoc();if(!this.pagesIndexed||!e)return;let t=this.wholeEntries,i=He(e,t),a=this.wantedQuotes().filter(s=>!i.has(s)),o=this.batch!==null,l={id:++this.searchSeq,doc:e,wholeEntries:t};if(this.batch=l,a.length===0){o&&this.worker?.postMessage({type:"SEARCH_BATCH",searchId:l.id,quotes:[]}),this.finishBatch(l);return}if(this.indexing=!0,!this.worker){this.searchOnMainThread(l,a).catch(s=>{console.error("[CitationsPdfPane] Search failed:",s),this.finishBatch(l)});return}this.worker.postMessage({type:"SEARCH_BATCH",searchId:l.id,quotes:a,wholeEntries:t}),this.startReadyTimer()}async searchOnMainThread(e,t){let i=await Jo(e.doc),a=()=>this.batch!==e;await bt(o=>e.wholeEntries?i.searchEntry(o,a):i.search(o,a),t,a,(o,l)=>{this.storeResults(e,o),l&&this.finishBatch(e)})}storeResults(e,t){let i=He(e.doc,e.wholeEntries);for(let{quote:a,match:o}of t)i.set(a,o);this.isCurrent(e)&&(this.paintMountedPages(),this.answerReveal())}finishBatch(e){if(this.batch===e&&(this.batch=null,this.indexing=!1),!this.isCurrent(e))return;let t=He(e.doc,e.wholeEntries);this.highlights.every(i=>t.has(i.quote))&&this.fireLocated(this.highlights.filter(i=>t.get(i.quote)===null).map(i=>i.quote))}isCurrent(e){return e.doc===this.cachedDoc()&&e.wholeEntries===this.wholeEntries}answerReveal(){if(!this.revealPending||!this.pagesIndexed)return;let e=this.cachedDoc(),t=null;this.activeQuote&&(t=e?He(e,this.wholeEntries).get(this.activeQuote):void 0),t!==void 0&&(this.revealPending=!1,t?this.revealMatch(t.initialPage):this.activeQuote&&this.dispatchEvent(new CustomEvent("search-no-matches",{bubbles:!0,composed:!0})))}async revealMatch(e){let t=this.scroller(),i=this.boxes[e-1];if(!t||!i)return;let a=++this.revealSeq,o=this.pdfDoc,l=t.scrollTop,s=l+t.clientHeight;i.bottom<=l||i.top>=s?(t.scrollTop=i.top-16,this.pinnedPage={page:e,scrollTop:t.scrollTop},this.currentPage=e):this.pinnedPage=null,this.syncMounted();let c;for(;c!==this.mounted.get(e)?.drawn;)c=this.mounted.get(e)?.drawn,await c;if(a!==this.revealSeq||o!==this.pdfDoc)return;let d=this.mounted.get(e)?.textLayer.querySelector(".evidence-box");d&&gt(d,t)}jumpToPage(e){let t=this.boxes[e-1],i=this.scroller();!t||!i||(this.revealSeq++,this.currentPage=e,i.scrollTop=t.top-16,this.pinnedPage={page:e,scrollTop:i.scrollTop},this.syncMounted())}prevPage(){!this.loading&&this.currentPage>1&&this.jumpToPage(this.currentPage-1)}nextPage(){!this.loading&&this.currentPage<this.totalPages&&this.jumpToPage(this.currentPage+1)}render(){let e=this.loading||this.indexing;return Be`
      <div class="toolbar">
        <div class="toolbar-title-group">
          ${this.showBackButton?Be`
            <agys-button
              class="back-btn"
              variant="primary"
              leading-icon="arrow_back"
              @click=${this.handleBack}
              tooltip="Return to manuscript"
            >
              Back to manuscript
            </agys-button>
          `:St}
          <span class="source-badge">${this.sourceLabel}</span>
          <div class="searching-indicator" role="status" aria-live="polite">
            ${e?Be`
                  <span class="mini-spinner" aria-hidden="true"></span>
                  <span>${this.loading?"Loading...":this.searchingMessage}</span>
                `:St}
          </div>
        </div>
        <div class="page-controls">
          <agys-button
            class="tool-btn"
            variant="ghost"
            icon-only
            leading-icon="chevron_left"
            label="Previous page"
            tooltip="Previous page"
            ?disabled=${this.currentPage<=1||this.loading}
            @click=${this.prevPage}
          ></agys-button>
          <span class="page-indicator">Page ${this.currentPage} / ${this.totalPages||1}</span>
          <agys-button
            class="tool-btn"
            variant="ghost"
            icon-only
            leading-icon="chevron_right"
            label="Next page"
            tooltip="Next page"
            ?disabled=${this.currentPage>=this.totalPages||this.loading}
            @click=${this.nextPage}
          ></agys-button>
        </div>
      </div>
      <div class="viewer-viewport">
        <agys-alert class="load-error" .message=${this.errorMessage}></agys-alert>
        ${this.loading?Be`
              <div class="loading-overlay" role="status" aria-live="polite">
                <div class="spinner"></div>
                <div class="overlay-text">Loading PDF...</div>
                <div class="shimmer"></div>
              </div>
            `:St}
        <div
          class="viewer-container ${this.searchMode==="manuscript"?"clickable":""}"
          tabindex=${this.pageSizes.length>0?0:-1}
          role="region"
          aria-label="PDF pages"
          @scroll=${this.onScroll}
          @click=${this.onClick}
        >
          ${this.errorMessage?St:this.pageSizes.map((t,i)=>{let a=Ue(t.width,this.room);return Be`<div
                  class="page-wrapper"
                  data-page=${i+1}
                  style="width: ${t.width*a}px; height: ${t.height*a}px"
                ></div>`})}
        </div>
      </div>
    `}};T.styles=Ho`
    :host {
      /* A PDF page is white paper in both themes; no shared token fits. */
      --cit-pdf-paper: #ffffff;
      /*
       * Highlights sit on the white page, so they keep the light-mode colours
       * in both themes: the dark-mode tokens are pale and fade on white.
       * ok, warn and bad (and their -soft) copy the light --agys-ok,
       * --agys-warn, --agys-bad, --agys-ok-soft, --agys-warn-soft and
       * --agys-bad-soft in shell.css. neutral copies the light
       * --agys-ink-soft; shell.css has no neutral -soft, so it is mixed here
       * like the -strong fills.
       */
      --cit-paper-ok: #188038;
      --cit-paper-warn: #b06000;
      --cit-paper-bad: #d93838;
      --cit-paper-neutral: #5f6368;
      --cit-paper-ok-soft: rgba(24, 128, 56, 0.14);
      --cit-paper-warn-soft: rgba(223, 142, 29, 0.16);
      --cit-paper-bad-soft: rgba(217, 56, 56, 0.13);
      --cit-paper-neutral-soft: color-mix(in srgb, var(--cit-paper-neutral) 12%, transparent);
      --cit-paper-ok-strong: color-mix(in srgb, var(--cit-paper-ok) 30%, transparent);
      --cit-paper-warn-strong: color-mix(in srgb, var(--cit-paper-warn) 30%, transparent);
      --cit-paper-bad-strong: color-mix(in srgb, var(--cit-paper-bad) 30%, transparent);
      --cit-paper-neutral-strong: color-mix(in srgb, var(--cit-paper-neutral) 26%, transparent);
      /* Corner of a highlight on a line of text; --agys-radius-sm (6px) would
         round a one-line box into a pill. */
      --cit-hl-radius: 2px;
      display: flex;
      flex-direction: column;
      height: 100%;
      background: var(--agys-canvas);
      font-family: var(--agys-font);
      overflow: hidden;
      position: relative;
    }
    .toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-height: calc(var(--agys-control-h) + 8px);
      box-sizing: border-box;
      padding: 4px 12px;
      background: var(--agys-sunken);
      font-size: 12px;
    }
    /* Shrinks and wraps (badge and busy indicator onto a second line) rather
       than pushing the page controls out of the clipped toolbar: Back to
       manuscript doesn't wrap. */
    .toolbar-title-group {
      display: flex;
      flex: 1 1 auto;
      flex-wrap: wrap;
      align-items: center;
      gap: 4px 8px;
      min-width: 0;
    }
    .source-badge {
      min-width: 0;
      overflow-wrap: anywhere;
      font-size: 11px;
      font-weight: 600;
      color: var(--agys-ink-soft);
      padding: 2px 8px;
      border-radius: 999px;
      background: var(--agys-paper);
    }
    .page-controls { display: flex; flex: none; align-items: center; gap: 4px; }
    .page-indicator { font-family: var(--agys-font-mono); font-size: 11px; font-variant-numeric: tabular-nums; padding: 0 4px; color: var(--agys-ink-soft); }
    .viewer-viewport {
      position: relative;
      display: flex;
      flex-direction: column;
      flex: 1;
      min-height: 0;
    }
    .viewer-container {
      flex: 1;
      min-height: 0;
      overflow: auto;
      /* Keeps the room the same whether or not the box scrolls, so a page
         drawn to fit doesn't then overflow by a scrollbar. */
      scrollbar-gutter: stable;
      display: flex;
      flex-direction: column;
      align-items: safe center;
      /* pageBoxes() does the same sums in TS, so the gap and padding come from
         its constants (equal to --agys-space-3 and --agys-space-4) instead of
         the tokens: CSS and maths can't drift apart. */
      gap: ${12}px;
      padding: ${16}px;
      /* Page offsetTop is measured from here. */
      position: relative;
      background: var(--agys-sunken);
    }
    .viewer-container:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }
    .page-wrapper {
      position: relative;
      flex: none;
      background: var(--cit-pdf-paper);
      box-shadow: var(--agys-lift-2);
      border-radius: var(--agys-radius-sm);
      overflow: clip;
    }
    .page-wrapper > canvas { display: block; }
    .text-layer {
      position: absolute;
      top: 0; left: 0; right: 0; bottom: 0;
      overflow: hidden;
      line-height: 1;
      pointer-events: none;
    }
    .text-layer span {
      position: absolute;
      white-space: pre;
      cursor: text;
      transform-origin: 0% 0%;
      color: transparent;
    }
    .hl-rect {
      position: absolute;
      border-radius: var(--cit-hl-radius);
      pointer-events: auto;
      z-index: 5;
    }
    .viewer-container.clickable .hl-rect { cursor: pointer; }
    .hl-rect.active { z-index: 6; }
    .hl-rect.tone-supported { background: var(--cit-paper-ok-soft); }
    .hl-rect.tone-supported.active { background: var(--cit-paper-ok-strong); }
    .hl-rect.tone-needs-attention { background: var(--cit-paper-warn-soft); }
    .hl-rect.tone-needs-attention.active { background: var(--cit-paper-warn-strong); }
    .hl-rect.tone-unresolved { background: var(--cit-paper-neutral-soft); }
    .hl-rect.tone-unresolved.active { background: var(--cit-paper-neutral-strong); }
    .hl-rect.tone-unsupported { background: var(--cit-paper-bad-soft); }
    .hl-rect.tone-unsupported.active { background: var(--cit-paper-bad-strong); }
    .evidence-box {
      position: absolute;
      border-radius: var(--agys-radius-sm);
      pointer-events: none;
      z-index: 10;
    }
    .evidence-box.tone-supported { border: 2px solid var(--cit-paper-ok); }
    .evidence-box.tone-needs-attention { border: 2px solid var(--cit-paper-warn); }
    .evidence-box.tone-unresolved { border: 2px solid var(--cit-paper-neutral); }
    .evidence-box.tone-unsupported { border: 2px solid var(--cit-paper-bad); }
    .load-error:not([empty]) { margin: var(--agys-space-4); }

    .spinner {
      width: 28px; height: 28px;
      border: 3px solid var(--agys-rule);
      border-top-color: var(--agys-accent);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    .mini-spinner {
      display: inline-block; width: 12px; height: 12px;
      border: 2px solid var(--agys-rule);
      border-top-color: var(--agys-accent);
      border-radius: 50%;
      animation: spin 0.8s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .shimmer {
      width: 140px; height: 3px; border-radius: 2px;
      background: linear-gradient(90deg, transparent, var(--agys-accent), transparent);
      background-size: 200% 100%;
      animation: pulse 1.5s infinite;
    }
    @keyframes pulse { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

    .searching-indicator { display: flex; align-items: center; gap: 6px; font-size: 11px; opacity: 0.85; }
    .overlay-text { font-size: 13px; font-weight: 500; }

    .loading-overlay {
      position: absolute;
      top: 0; left: 0; right: 0; bottom: 0;
      background: color-mix(in srgb, var(--agys-canvas) 85%, transparent);
      backdrop-filter: blur(4px);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      z-index: 200;
      gap: 10px;
    }
  `,h([oe({type:String})],T.prototype,"pdfUrl",2),h([oe({type:String})],T.prototype,"activeQuote",2),h([oe({attribute:!1})],T.prototype,"highlights",2),h([oe({type:String})],T.prototype,"sourceLabel",2),h([oe({type:Boolean})],T.prototype,"showBackButton",2),h([oe({type:Number})],T.prototype,"searchTriggerId",2),h([oe({type:String})],T.prototype,"searchMode",2),h([oe({type:String})],T.prototype,"searchingMessage",2),h([oe({type:Boolean})],T.prototype,"wholeEntries",2),h([we()],T.prototype,"currentPage",2),h([we()],T.prototype,"totalPages",2),h([we()],T.prototype,"loading",2),h([we()],T.prototype,"indexing",2),h([we()],T.prototype,"errorMessage",2),h([we()],T.prototype,"pageSizes",2),h([we()],T.prototype,"room",2),T=h([qo("citations-pdf-pane")],T);import{css as os,html as ss,LitElement as ls}from"lit";import{customElement as cs,property as ds}from"lit/decorators.js";var Et=class{constructor(r,e){this.host=r;this.breakpointPx=e;this.isWide=!1;this.observer=new ResizeObserver(([r])=>{this.setWidth(r.contentRect.width)});r.addController(this)}hostConnected(){this.setWidth(this.host.clientWidth),this.observer.observe(this.host)}hostDisconnected(){this.observer.disconnect()}setWidth(r){let e=r>this.breakpointPx;e!==this.isWide&&(this.isWide=e,this.host.requestUpdate())}};import{css as ns,html as rs,LitElement as is}from"lit";import{customElement as as,property as Tt}from"lit/decorators.js";var bn=120,se=class extends is{constructor(){super(...arguments);this.orientation="horizontal";this.percent=50;this.dragging=!1;this.minPaneSize=bn;this.isVerticalDrag=!1;this.startPos=0;this.startPaneSize=0;this.totalSize=0;this.handlePointerDown=e=>{if(e.button!==0)return;let t=this.parentElement,i=this.previousElementSibling;if(!(!t||!i)&&(this.isVerticalDrag=this.orientation==="vertical",this.totalSize=this.sizeOf(t),!(this.totalSize<=2*this.minPaneSize))){this.startPaneSize=this.sizeOf(i),this.startPos=this.pointerPos(e),this.dragging=!0;try{this.setPointerCapture(e.pointerId)}catch{}window.addEventListener("pointermove",this.handlePointerMove),window.addEventListener("pointerup",this.handlePointerUp),window.addEventListener("pointercancel",this.handlePointerUp),e.preventDefault()}};this.handlePointerMove=e=>{if(!this.dragging)return;let t=this.startPaneSize+this.pointerPos(e)-this.startPos,i=Math.min(this.totalSize-this.minPaneSize,Math.max(this.minPaneSize,t)),a=Math.round(i/this.totalSize*100);a!==this.percent&&(this.percent=a,this.dispatchEvent(new CustomEvent("pane-resize",{detail:{percent:a},bubbles:!0,composed:!0})))};this.handlePointerUp=e=>{if(this.dragging){this.dragging=!1,this.cleanupWindowListeners();try{this.releasePointerCapture(e.pointerId)}catch{}}}}connectedCallback(){super.connectedCallback(),this.setAttribute("role","separator"),this.setAttribute("tabindex","0"),this.addEventListener("pointerdown",this.handlePointerDown)}disconnectedCallback(){super.disconnectedCallback(),this.removeEventListener("pointerdown",this.handlePointerDown),this.cleanupWindowListeners()}pointerPos(e){return this.isVerticalDrag?e.clientX:e.clientY}sizeOf(e){let t=e.getBoundingClientRect();return this.isVerticalDrag?t.width:t.height}cleanupWindowListeners(){window.removeEventListener("pointermove",this.handlePointerMove),window.removeEventListener("pointerup",this.handlePointerUp),window.removeEventListener("pointercancel",this.handlePointerUp)}render(){return rs`<div class="handle-grip"></div>`}};se.styles=ns`
    :host {
      display: flex;
      align-items: center;
      justify-content: center;
      height: 8px;
      margin: -4px 0;
      cursor: row-resize;
      background: transparent;
      position: relative;
      z-index: 10;
      flex-shrink: 0;
      user-select: none;
      touch-action: none;
    }
    :host::before {
      content: '';
      position: absolute;
      inset: 50% 0 auto 0;
      height: 1px;
      background: var(--agys-rule);
    }
    :host([aria-orientation='vertical']) {
      width: 8px;
      height: auto;
      margin: 0 -4px;
      cursor: col-resize;
    }
    :host([aria-orientation='vertical'])::before {
      inset: 0 auto 0 50%;
      width: 1px;
      height: auto;
    }
    :host(:hover),
    :host([dragging]) {
      background: transparent;
    }
    .handle-grip {
      position: relative;
      width: 32px;
      height: 4px;
      border-radius: 2px;
      background: var(--agys-rule);
      transition: background 0.12s ease, width 0.12s ease, height 0.12s ease;
    }
    :host([aria-orientation='vertical']) .handle-grip {
      width: 4px;
      height: 32px;
    }
    :host(:hover) .handle-grip,
    :host([dragging]) .handle-grip {
      width: 44px;
      background: var(--agys-accent);
    }
    :host([aria-orientation='vertical']:hover) .handle-grip,
    :host([aria-orientation='vertical'][dragging]) .handle-grip {
      width: 4px;
      height: 44px;
    }
  `,h([Tt({reflect:!0,attribute:"aria-orientation"})],se.prototype,"orientation",2),h([Tt({type:Number,reflect:!0,attribute:"aria-valuenow"})],se.prototype,"percent",2),h([Tt({type:Boolean,reflect:!0})],se.prototype,"dragging",2),h([Tt({type:Number})],se.prototype,"minPaneSize",2),se=h([as("citations-resize-handle")],se);var us=900,ps=360,Ne=class extends ls{constructor(){super(...arguments);this.percent=50;this.layout=new Et(this,us)}render(){let e=this.layout.isWide,t=e?ps:bn;return ss`
      <div class="split ${e?"side-by-side":""}">
        <div
          class="pane start"
          style="--start-size: ${this.percent}%; --min-size: ${t}px;"
        >
          <slot name="start"></slot>
        </div>
        <citations-resize-handle
          .orientation=${e?"vertical":"horizontal"}
          .percent=${this.percent}
          .minPaneSize=${t}
          @pane-resize=${this.handlePaneResize}
        ></citations-resize-handle>
        <div class="pane end">
          <slot name="end"></slot>
        </div>
      </div>
    `}handlePaneResize(e){this.percent=e.detail.percent}};Ne.styles=os`
    :host {
      display: block;
      min-height: 0;
      overflow: hidden;
    }
    .split {
      display: flex;
      flex-direction: column;
      height: 100%;
    }
    .split.side-by-side {
      flex-direction: row;
    }
    .pane {
      display: flex;
      flex-direction: column;
      min-width: 0;
      min-height: 0;
      overflow: hidden;
    }
    .start {
      flex: 0 0 clamp(
          var(--min-size),
          var(--start-size),
          calc(100% - var(--min-size)));
    }
    .end {
      flex: 1 1 0;
    }
    ::slotted(*) {
      flex: 1 1 0;
      min-width: 0;
      min-height: 0;
    }
  `,h([ds({type:Number})],Ne.prototype,"percent",2),Ne=h([cs("citations-split-pane")],Ne);var je={kind:"manuscript"},ui={kind:"none"},pi={kind:"searched",notFound:new Set},bs={kind:"noText"},vs=3e4;function ys(n){return n.manuscriptType==="markdown"?{kind:"markdown",content:n.markdownContent||""}:{kind:"pdf",url:n.pdfUrl??""}}var Y=class extends fs{constructor(){super(...arguments);this.controller=new Ye(this);this.documentSource=je;this.searchTriggerId=0;this.stepNotice=ui;this.revealSelectedId=0;this.manuscriptSearch=pi;this.highlights=[];this.renderedState=this.controller.getState();this.handleKeydown=e=>{if(!(e.ctrlKey||e.metaKey||e.altKey||e.composedPath().some(t=>t instanceof HTMLInputElement))){switch(e.key){case"j":this.step(1);break;case"k":this.step(-1);break;case"F8":this.step(e.shiftKey?-1:1);break;case"e":this.toggleSelectedReviewed();break;case"Escape":if(!this.closeCurrent())return;break;default:return}e.preventDefault()}}}willUpdate(){let e=this.controller.getState(),t=this.renderedState;this.renderedState=e,e.claims!==t.claims&&(this.manuscriptSearch=pi,this.highlights=[]),(e.claims!==t.claims||e.activeTab!==t.activeTab)&&(this.documentSource=je);let i=this.documentHighlights(e);vr(i,this.highlights)||(this.highlights=i)}documentHighlights(e){let t=this.documentSource;switch(t.kind){case"manuscript":return mr(e);case"evidence":return[br(e.claims[t.claimIndex],t.quote)];case"reference":return[];default:return t}}showDocument(e){this.documentSource=e,this.searchTriggerId++}showSnackbar(e){this.renderRoot.querySelector("citations-snackbar")?.show(e,vs)}handleShowManuscript(){this.showDocument(je)}handleShowEvidence(e){this.showDocument({kind:"evidence",...e.detail})}handleShowSource(e){this.showDocument({kind:"reference",...e.detail})}handleEvidenceChange(e){let t=this.documentSource;t.kind==="evidence"&&t.claimIndex===e.detail.claimIndex&&this.showDocument({...t,quote:e.detail.quote})}handleHighlightClick(e){if(this.documentSource.kind!=="manuscript")return;let{quote:t}=e.detail,i=this.controller.getState();if(i.activeTab==="CLAIMS"){let a=te(i),o=a.find(l=>l.snippet===t);if(!o)return;if(o!==V(a,i.selectedClaimIndex)){this.controller.applyUserPatch({selectedClaimIndex:o.claims[0].index});return}}else{let a=ue(i).filter(l=>l.ref.title===t),o=a.find(l=>l.ref.id===i.selectedRefId)??a[0];if(!o)return;if(o.ref.id!==i.selectedRefId){this.controller.applyUserPatch({selectedRefId:o.ref.id});return}}this.revealSelectedId++}handleHighlightsLocated(e){if(this.documentSource.kind!=="manuscript")return;if(e.detail.noText){this.manuscriptSearch=bs;return}let t=new Set(e.detail.notFound),i=this.manuscriptSearch;i.kind==="searched"&&yr(t,i.notFound)||(this.manuscriptSearch={kind:"searched",notFound:t})}handleNoMatches(){this.documentSource.kind==="evidence"&&this.showSnackbar("Could not find the evidence text in the reference source. It might be hallucinated or rephrased by the agent.")}step(e){let{selections:t,current:i}=ot(this.controller.getState());if(t.length===0)return;let a=hr(i,t.length,e);this.controller.applyUserPatch(t[a.index]),this.showDocument(je),this.stepNotice=a.wrapped?{kind:"wrapped",to:e===1?"first":"last"}:ui}handleStep(e){this.step(e.detail.direction)}connectedCallback(){super.connectedCallback(),document.addEventListener("keydown",this.handleKeydown)}disconnectedCallback(){super.disconnectedCallback(),document.removeEventListener("keydown",this.handleKeydown)}closeCurrent(){if(this.documentSource.kind!=="manuscript")return this.showDocument(je),!0;let e=this.controller.getState();return Zt(e)?(this.controller.applyUserPatch(e.activeTab==="CLAIMS"?{selectedClaimIndex:void 0}:{selectedRefId:void 0}),!0):!1}toggleSelectedReviewed(){let e=this.controller.getState(),t=Zt(e);t&&this.controller.applyUserPatch({reviewed:rt(e,t)})}renderDocument(e){let t=this.documentSource;if(t.kind==="manuscript"){let l=ys(e);return this.renderPane(l,l.kind==="markdown"?"Manuscript (Markdown)":"Manuscript PDF",gr(e))}let[i,a]=t.kind==="reference"?[t.refId,""]:[e.claims[t.claimIndex].ref_id,t.quote],o=this.referenceSourceLabel(e,i);return this.renderPane(t.document,o,a)}referenceSourceLabel(e,t){return`Reference ${tt(t,e.bibliographyMap.get(t)?.ref)}`}searchingMessage(e){return e?this.controller.getState().activeTab==="CLAIMS"?"Finding claims in manuscript...":"Finding references in manuscript...":"Finding evidence in reference..."}renderPane(e,t,i){let a=this.documentSource.kind==="manuscript",o=a?"manuscript":"reference",l=this.searchingMessage(a),s=a&&this.controller.getState().activeTab==="BIBLIOGRAPHY";switch(e.kind){case"markdown":return Ve`
          <citations-markdown-pane
            .content=${e.content}
            .activeQuote=${i}
            .highlights=${this.highlights}
            .sourceLabel=${t}
            .showBackButton=${!a}
            .searchTriggerId=${this.searchTriggerId}
            .searchMode=${o}
            .searchingMessage=${l}
            .wholeEntries=${s}
          ></citations-markdown-pane>
        `;case"pdf":return Ve`
          <citations-pdf-pane
            .pdfUrl=${e.url}
            .activeQuote=${i}
            .highlights=${this.highlights}
            .sourceLabel=${t}
            .showBackButton=${!a}
            .searchTriggerId=${this.searchTriggerId}
            .searchMode=${o}
            .searchingMessage=${l}
            .wholeEntries=${s}
          ></citations-pdf-pane>
        `;default:return e}}render(){let e=this.controller.getState();return Ve`
      <citations-split-pane>
        <div
          slot="start"
          class="document"
          @highlight-click=${this.handleHighlightClick}
          @highlights-located=${this.handleHighlightsLocated}
          @search-no-matches=${this.handleNoMatches}
          @back-to-manuscript=${this.handleShowManuscript}
        >
          ${this.renderDocument(e)}
        </div>
        <div
          slot="end"
          class="panel"
          @show-in-manuscript=${this.handleShowManuscript}
          @show-evidence=${this.handleShowEvidence}
          @show-source=${this.handleShowSource}
          @evidence-change=${this.handleEvidenceChange}
        >
          <citations-header
            .stepNotice=${this.stepNotice}
            @citations-step=${this.handleStep}
          ></citations-header>
          ${gs(e.activeTab,[["CLAIMS",()=>Ve`
                  <citations-claims-tab
                    class="list"
                    .documentSource=${this.documentSource}
                    .revealSelectedId=${this.revealSelectedId}
                    .manuscriptSearch=${this.manuscriptSearch}
                  ></citations-claims-tab>
                `]],()=>Ve`
              <citations-bib-tab
                class="list"
                .documentSource=${this.documentSource}
                .revealSelectedId=${this.revealSelectedId}
                .manuscriptSearch=${this.manuscriptSearch}
              ></citations-bib-tab>
            `)}
        </div>
      </citations-split-pane>
      <citations-snackbar></citations-snackbar>
    `}};Y.styles=hs`
    :host {
      display: flex;
      flex-direction: column;
      height: 100%;
      width: 100%;
      background: var(--agys-canvas);
      color: var(--agys-ink);
      font-family: var(--agys-font);
      overflow: hidden;
    }
    citations-split-pane {
      flex: 1 1 0;
      min-height: 0;
    }
    .document,
    .panel {
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .document {
      --cit-viewer-bg: var(--agys-canvas);
    }
    /* The lists adapt to the panel's width with container queries. */
    .panel {
      container-type: inline-size;
    }
    .document > *,
    .panel > .list {
      flex: 1 1 0;
      min-height: 0;
    }
  `,h([qe()],Y.prototype,"documentSource",2),h([qe()],Y.prototype,"searchTriggerId",2),h([qe()],Y.prototype,"stepNotice",2),h([qe()],Y.prototype,"revealSelectedId",2),h([qe()],Y.prototype,"manuscriptSearch",2),Y=h([ms("citations-main-view")],Y);var xs="./api/proxy",ws="./api/workspace-file",Ss="./api/artifact",ks="./api/reference-files",hi="extractionPath",fi="verificationPath",mi="factCheckPath",gi="manuscriptPath",bi="referencesPaths",Es="activeTab",vi="reviewed",Rt=class{constructor(){this.container=null;this.viewConfig=null;this.ctx=null}async init(r){this.container=r;try{r.textContent="",this.viewConfig=document.createElement("citations-main-view"),r.appendChild(this.viewConfig),this.viewConfig.controller.onTabChange=e=>{this.post({activeTab:e})},this.viewConfig.controller.onReviewedChange=(e,t)=>{this.post({[vi]:{...Cs(e,t),claimCards:null}})},console.log("[CitationsViewer] Initialised.")}catch(e){let t=e instanceof Error?e.message:String(e);throw r.dispatchEvent(new le("Citations Init Failed",t)),e}}async destroy(){this.viewConfig&&(this.viewConfig.controller.onTabChange=void 0,this.viewConfig.controller.onReviewedChange=void 0,this.viewConfig.controller.reset()),this.container&&(this.container.textContent="",this.container=null),this.viewConfig=null,this.ctx=null}post(r){this.ctx?.postState(r).catch(e=>{console.warn("[CitationsViewer] Failed to post state:",e)})}getStateKey(r){let e=xi(r[bi]),t=e?Object.keys(e).sort().map(i=>[i,e[i]]):null;return JSON.stringify({extractionPath:r[hi]??"",verificationPath:r[fi]??"",factCheckPath:r[mi]??"",manuscriptPath:r[gi]??"",referencesPaths:t,revision:r.revision??null})}async reconcile(r,e){this.ctx=e;let t=r[hi]??"",i=r[fi]??"",a=r[mi]??"",o=r[gi]??"",l=xi(r[bi]),s=Rs(r[Es])||null;if(this.viewConfig?.controller.setData({reviewed:Ts(r[vi])}),!t)return this.viewConfig?.controller.setData({bibliographyMap:new Map,claims:[],manuscriptPath:"",manuscriptType:"none",markdownContent:"",pdfUrl:"",referencePapers:new Map,selectedRefId:void 0,selectedClaimIndex:void 0,uploadStates:{},conversationId:e.getConversationId(),...s?{activeTab:s}:{}}),{status:"rendered"};let{manuscriptType:c,markdownContent:d,pdfUrl:u}=await this.loadManuscript(o,e),[p,m,f]=await Promise.all([this.fetchJson(t,e),this.fetchJson(i,e),this.fetchJson(a,e)]),g=p.data;if(!g){let S=p.error??"the file does not contain a JSON object";throw new Error(`Could not load ${t}: ${S}`)}let v=await this.loadAllReferences(l,g,o,e),{bibliographyMap:b,claims:y}=Ls(g,m.data,f.data);return this.viewConfig?.controller.setData({bibliographyMap:b,claims:y,manuscriptType:c,manuscriptPath:o,markdownContent:d,pdfUrl:u,referencePapers:v,selectedClaimIndex:void 0,uploadStates:{},conversationId:e.getConversationId(),...s?{activeTab:s}:{}}),{status:"rendered"}}resolveUrl(r,e){if(!r)return"";let t;if(Ke(r))t=new URL(`${xs}?url=${encodeURIComponent(r)}`,e.baseUrl);else{let i=e.getConversationId();r.includes("/")?t=new URL(`${ws}?conversationId=${encodeURIComponent(i)}&filepath=${encodeURIComponent(r)}`,e.baseUrl):t=new URL(`${Ss}?conversationId=${encodeURIComponent(i)}&filename=${encodeURIComponent(r)}`,e.baseUrl)}return Si(t,e).href}async findExistingFiles(r,e){if(r.length===0)return new Set;try{let t=Si(new URL(ks,e.baseUrl),e),i=await ce(t.href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({conversationId:e.getConversationId(),paths:r})});if(!i.ok)throw new Error(`HTTP ${i.status}`);let a=await i.json(),o=typeof a=="object"&&a!==null?a.existing:void 0;if(!Array.isArray(o))throw new Error("response has no existing list");return new Set(o.filter(l=>typeof l=="string"))}catch(t){return console.warn("[CitationsViewer] Could not check which reference files exist:",t),new Set}}async fetchData(r,e,t){if(!r)return{data:null};let i;try{let a=this.resolveUrl(r,e),o=await ce(a);if(!o.ok)return console.error(`[CitationsViewer] Failed to fetch ${r} from ${a}: status ${o.status}`),{data:null,error:o.status===404?"file not found (HTTP 404)":`HTTP ${o.status}`};i=await o.text()}catch(a){return console.error(`[CitationsViewer] Error fetching ${r}:`,a),{data:null,error:`request failed (${yi(a)})`}}if(t==="text")return{data:i};try{return{data:JSON.parse(i)}}catch(a){return console.error(`[CitationsViewer] Error parsing ${r}:`,a),{data:null,error:`not valid JSON (${yi(a)})`}}}fetchJson(r,e){return this.fetchData(r,e,"json")}async fetchText(r,e){return(await this.fetchData(r,e,"text")).data}async loadManuscript(r,e){if(!r)return{manuscriptType:"none"};if(Ct(r))return{manuscriptType:"pdf",pdfUrl:this.resolveUrl(r,e)};let t=await this.fetchText(r,e);return{manuscriptType:"markdown",markdownContent:t??void 0}}async loadReferencePaper(r,e,t){let[i]=r;if(Ct(i)){let o=r.find(l=>Ke(l)||e.has(l));return o===void 0?void 0:{kind:"pdf",url:this.resolveUrl(o,t)}}let a=await this.fetchText(i,t);return a===null?{kind:"unreadable"}:{kind:"markdown",content:a}}async loadAllReferences(r,e,t,i){let a=Is(e,r,t),o=await this.findExistingFiles(Array.from(a.values()).flat().filter(c=>Ct(c)&&!Ke(c)),i),l=await Promise.all(Array.from(a.entries()).map(async([c,d])=>[c,await this.loadReferencePaper(d,o,i)])),s=new Map;for(let[c,d]of l)d!==void 0&&s.set(c,d);return s}};function yi(n){return n instanceof Error?n.message:String(n)}function xi(n){if(typeof n!="object"||n===null||Array.isArray(n))return;let r={};for(let[e,t]of Object.entries(n))typeof t=="string"&&(r[e]=t);return r}function wi(n){let r={};if(typeof n!="object"||n===null||Array.isArray(n))return r;for(let[e,t]of Object.entries(n)){let i=t?.finding;typeof i=="string"&&(r[e]={finding:i})}return r}function Ts(n){let r=n??{};return{references:wi(r.references),attributedClaims:wi(r.attributedClaims)}}function Cs(n,r){let e=t=>{let i={};for(let[a,o]of Object.entries(n[t]))r[t][a]?.finding!==o.finding&&(i[a]=o);for(let a of Object.keys(r[t]))a in n[t]||(i[a]=null);return i};return{references:e("references"),attributedClaims:e("attributedClaims")}}function Rs(n){return Object.values(j).includes(n)?n:void 0}function Ct(n){return n.toLowerCase().endsWith(".pdf")}function Ke(n){return n.startsWith("http://")||n.startsWith("https://")}function Si(n,r){try{let e=new URL(r.baseUrl).searchParams.get("token");e&&!n.searchParams.has("token")&&n.searchParams.set("token",e)}catch{}return n}function Ms(n){let r=n.lastIndexOf("/");return r!==-1?n.substring(0,r+1):""}function Is(n,r,e){let t=new Map;if(r)for(let[o,l]of Object.entries(r))l&&t.set(o,l);let i=Ke(e)?"":Ms(e);for(let o of n.references||[])t.has(o.id)||t.set(o.id,`${i}${o.id}.pdf`);let a=new Map;for(let[o,l]of t){let s=`${o}.pdf`;a.set(o,Ct(l)&&!Ke(l)&&l!==s?[l,s]:[l])}return a}function Ps(n){return new Map(n?.map(r=>[r.ref_id,r])??[])}function As(n){let r=new Map;for(let e of n){let t=r.get(e.ref_id);t||(t=new Map,r.set(e.ref_id,t)),t.set(e.claim.trim(),e)}return r}function $s(n,r){let e=[],t=n.attributed_points||[],i=n.snippets||[];for(let a=0;a<t.length;a++){let o=t[a],l=o.text,s=o.directly_verifiable??!0,c=o.snippet_index!==void 0?i[o.snippet_index]:"";for(let d of n.reference_ids||[]){let u=r?.get(d)?.get(l.trim());r&&!u||e.push({ref_id:d,claim:l,verifiable:s,snippet:c,factCheck:u})}}return e}function Ls(n,r,e){if(!n)return{bibliographyMap:new Map,claims:[]};let t=Ps(r),i=e?As(e):null,a=new Set((n.citations||[]).flatMap(s=>s.reference_ids||[])),o=new Map;for(let s of n.references||[])o.set(s.id,{ref:s,verification:t.get(s.id)??void 0,cited:a.has(s.id)});let l=(n.citations||[]).flatMap(s=>$s(s,i));return{bibliographyMap:o,claims:l}}Nt({factory:()=>new Rt},{logPrefix:"CitationsViewer"});
