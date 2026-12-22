var Ol=Object.defineProperty;var Vl=Object.getOwnPropertyDescriptor;var p=(r,n,e,t)=>{for(var o=t>1?void 0:t?Vl(n,e):n,a=r.length-1,i;a>=0;a--)(i=r[a])&&(o=(t?i(n,e,o):i(o))||o);return t&&o&&Ol(n,e,o),o};function En(r,n,e){let t=document.createElement(r);return t.className=n,e!==void 0&&(t.textContent=e),t}var nt=class r extends Event{constructor(e,t){super(r.TYPE,{bubbles:!0,composed:!0});this.errorMessage=e;this.details=t}static{this.TYPE="viewer-error"}};var Yo="/api/events",Qo="/api/mutate",Zo="/api/notify",ea="/api/upload-artifact-file";function O(r,n){let e=window.sidecar;if(typeof e?.fetch=="function")return e.fetch(r,n);if(typeof r=="string"||r instanceof URL){let t=new URL(r,window.location.href);if(t.origin===window.location.origin){let o=new URLSearchParams(window.location.search).get("token");return o&&t.searchParams.set("token",o),fetch(t.toString(),n)}}return fetch(r,n)}function zl(r){return new Promise((n,e)=>{let t=new FileReader;t.onload=()=>{n(t.result)},t.onerror=()=>{e(new Error("Failed to read file as data URL"))},t.readAsDataURL(r)})}async function Pn(r){let n=r.content;if(!n&&r.file&&(n=await zl(r.file)),!n)throw new Error("Missing file content");let e={conversation_id:r.conversation_id,filename:r.filename,content:n};r.mime_type&&(e.mime_type=r.mime_type);let t=await O(`.${ea}`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});if(!t.ok){let o=await t.json().catch(()=>null);throw new Error(o?.error||`Upload failed: HTTP ${t.status}`)}return t.json()}import{css as I,html as E,LitElement as L,nothing as D,render as Hl}from"lit";import{customElement as Bl,property as or}from"lit/decorators";var $n="agys-dismiss",ye=class extends L{constructor(){super(...arguments);this.message="";this.details="";this.dismissible=!1;this.tone="error"}connectedCallback(){super.connectedCallback(),this.syncEmpty()}willUpdate(){this.syncEmpty()}updated(){this.syncActionTone()}syncEmpty(){this.toggleAttribute("empty",!this.message)}syncActionTone(){let e=this.shadowRoot?.querySelector('slot[name="action"]');if(!e)return;let t=this.tone==="warning"?"warn":"danger";for(let o of e.assignedElements({flatten:!0})){let a=o.localName==="agys-button"?[o]:o.querySelectorAll("agys-button");for(let i of a)i.getAttribute("variant")!==t&&i.setAttribute("variant",t)}}onDismiss(){this.dispatchEvent(new CustomEvent($n,{bubbles:!0,composed:!0}))}render(){let e=this.tone==="warning"?"status":"alert";return E`<div class="alert" role=${e} part="alert">${this.renderContent()}</div>`}renderContent(){return this.message?E`
      <div class="body">
        <div class="message">${this.message}</div>
        ${this.renderDetails()}
      </div>
      <slot name="action" @slotchange=${this.syncActionTone}></slot>
      ${this.renderDismiss()}
    `:D}renderDetails(){return this.details?E`<div class="details">${this.details}</div>`:D}renderDismiss(){return this.dismissible?E`<button type="button" class="dismiss" @click=${this.onDismiss}>Dismiss</button>`:D}};ye.styles=I`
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
  `,p([or({type:String})],ye.prototype,"message",2),p([or({type:String})],ye.prototype,"details",2),p([or({type:Boolean})],ye.prototype,"dismissible",2),p([or({type:String,reflect:!0})],ye.prototype,"tone",2),ye=p([Bl("agys-alert")],ye);var ta=1e3,Ul=3e4,Fn=window.location.href;function ra(r){return typeof r=="object"&&r!==null&&!Array.isArray(r)}function Wl(r){return ra(r)?ra(r.state):!1}function na(r,n){let e=null,t=!1;function o(l,c){let d=new URL(l,Fn);for(let[h,m]of Object.entries(c))d.searchParams.set(h,m);let u=n?.();return u&&d.searchParams.set("conversationId",u),d.href}async function a(){if(!t){t=!0;try{for(;e!=null;){let l=e;e=null;try{await r(l)}catch(c){console.error("[Sidecar UI] Error applying state update:",c)}}}finally{t=!1}}}let i=ta;function s(){let l=new URLSearchParams(window.location.search).get("token"),c=new EventSource(o(`.${Yo}`,l?{token:l}:{})),d=!1;c.onopen=()=>{i=ta},c.onmessage=u=>{let h;try{h=JSON.parse(u.data)}catch(m){console.error("[Sidecar UI] Error parsing SSE state event:",m);return}Wl(h)&&(e={...h.state},a())},c.onerror=()=>{!d&&c.readyState===EventSource.CLOSED&&(d=!0,c.close(),console.warn(`[Sidecar UI] SSE connection lost, retrying in ${i}ms`),setTimeout(()=>{i=Math.min(i*2,Ul),s()},i))}}s()}async function oa(r){let n=await O(new URL(`.${Qo}`,Fn).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(r)});if(n&&!n.ok)throw new Error(`Failed to post state: HTTP ${n.status}`)}async function aa(r,n){let e=n?{message:r,conversationId:n}:{message:r},t=await O(new URL(`.${Zo}`,Fn).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});if(t&&!t.ok)throw new Error(`Failed to notify agent: HTTP ${t.status}`)}var ql=.4;function Gl(r){let n=e=>{let t=e/255;return t<=.03928?t/12.92:((t+.055)/1.055)**2.4};return .2126*n(r.r)+.7152*n(r.g)+.0722*n(r.b)}function ar(){if(typeof document<"u"){let r=document.documentElement,n=sa(getComputedStyle(r).getPropertyValue("--background"));if(n)return Gl(n)<ql;if(r.classList.contains("dark")||r.getAttribute("data-theme")==="dark")return!0;if(r.classList.contains("light")||r.getAttribute("data-theme")==="light")return!1}return typeof window<"u"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}function sa(r){if(!r)return null;let n=r.trim(),e=n.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(e)return{r:+`0x${e[1]}`,g:+`0x${e[2]}`,b:+`0x${e[3]}`,a:Math.round(+`0x${e[4]}`/255*100)/100};let t=n.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(t)return{r:+`0x${t[1]}`,g:+`0x${t[2]}`,b:+`0x${t[3]}`};let o=n.match(/^#?([a-f\d])([a-f\d])([a-f\d])([a-f\d])$/i);if(o)return{r:+`0x${o[1]}${o[1]}`,g:+`0x${o[2]}${o[2]}`,b:+`0x${o[3]}${o[3]}`,a:Math.round(+`0x${o[4]}${o[4]}`/255*100)/100};let a=n.match(/^#?([a-f\d])([a-f\d])([a-f\d])$/i);if(a)return{r:+`0x${a[1]}${a[1]}`,g:+`0x${a[2]}${a[2]}`,b:+`0x${a[3]}${a[3]}`};let i=n.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+(?:\.\d+)?|\.\d+))?\s*\)$/i);if(i){let s={r:Number(i[1]),g:Number(i[2]),b:Number(i[3])};return i[4]!==void 0&&(s.a=Number(i[4])),s}return Kl(n)}function Kl(r){if(typeof document>"u"||typeof CSS>"u"||!CSS.supports("color",r))return null;let n=document.createElement("canvas");n.width=1,n.height=1;let e=n.getContext("2d",{willReadFrequently:!0});if(!e)return null;e.fillStyle=r,e.fillRect(0,0,1,1);let[t,o,a,i]=e.getImageData(0,0,1,1).data;return{r:t,g:o,b:a,a:i/255}}function ia(r){r.toggleAttribute("data-follow-host",!0),r.dataset.theme=ar()?"dark":"light"}var jl={r:16,g:16,b:16},Jl={r:250,g:250,b:250};function Ln(r=jl,n=Jl){if(typeof document<"u"){let e=getComputedStyle(document.documentElement),t=e.getPropertyValue("--background").trim()||e.getPropertyValue("--canvas-bg").trim()||e.getPropertyValue("--card").trim();if(t){let o=sa(t);if(o)return o}}return ar()?r:n}function Xl(r){let n=null,e=null,t=null,o=null,a=()=>{o===null&&(typeof requestAnimationFrame<"u"?o=requestAnimationFrame(()=>{o=null,r(ar(),Ln())}):r(ar(),Ln()))};return typeof window<"u"&&window.matchMedia&&(n=window.matchMedia("(prefers-color-scheme: dark)"),e=()=>a(),n.addEventListener("change",e)),typeof MutationObserver<"u"&&typeof document<"u"&&(t=new MutationObserver(()=>a()),t.observe(document.documentElement,{attributes:!0,attributeFilter:["class","data-theme","style"]})),()=>{o!==null&&typeof cancelAnimationFrame<"u"&&(cancelAnimationFrame(o),o=null),n&&e&&(n.removeEventListener("change",e),n=null,e=null),t&&(t.disconnect(),t=null)}}function Mn(r,n){return ia(r),Xl(()=>{ia(r),n?.()})}function An(r,n={}){let{canvasId:e="canvas",overlayId:t="ui-overlay",logPrefix:o="Sidecar"}=n,a=document.getElementById(e);if(!a)throw new Error(`Missing canvas container element (#${e}) in ui.html`);let i=a,s=i.querySelector(".canvas-placeholder"),l=En("div","viewer-host");i.appendChild(l);let c=document.getElementById(t);if(!c)throw new Error(`Missing overlay container element (#${t}) in ui.html`);let d=c,u=document.createElement("agys-alert");u.dismissible=!0,d.replaceChildren(u);function h(S,C=""){u.message=S,u.details=C}function m(){u.message="",u.details=""}u.addEventListener($n,m),i.addEventListener(nt.TYPE,S=>{S instanceof nt&&S.errorMessage&&h(S.errorMessage,S.details)});function g(S){return JSON.stringify(Object.keys(S).sort().map(C=>[C,S[C]]))}let f=null,b=null,y=null,x=window.location.href;async function N(S){let C=P.getConversationId(),ce=C&&S.conversationId==null?{...S,conversationId:C}:S;await oa(ce)}function k(S){aa(S,P.getConversationId()||void 0).catch(C=>{console.warn(`[${o}] Failed to notify agent:`,C)})}let P={getConversationId:()=>{let S=window.sidecar&&window.sidecar.conversationId||"";if(S)return S;let C=new URLSearchParams(window.location.search);return C.get("conversationId")||C.get("convId")||""},baseUrl:x,postState:N,notify:k};function ge(){if(f)return Promise.resolve(f);if(b)return b;l.replaceChildren(),y=null;let S=r.factory(P);return b=S.init(l).then(()=>(f=S,S),C=>{let ce=C instanceof Error?C.message:String(C);return console.error(`[${o}] Viewer init failed:`,C),h("Viewer initialisation failed",ce),k(`${o}: viewer initialisation failed: ${ce}`),null}).finally(()=>{b=null,s?.remove()}),b}async function rr(S){let C=await ge();if(!C)return;let ce=C.getStateKey?.(S)??g(S);if(ce===y)return;m();let nr;try{nr=await C.reconcile(S,P)}catch(rt){let Xo=rt instanceof Error?rt.message:String(rt);console.error(`[${o}] Reconciliation error:`,rt),h(Xo,rt instanceof Error?rt.stack:void 0),nr={status:"failed",message:Xo}}nr.status==="rendered"?y=ce:(y=null,k(`${o}: ${nr.message}`))}Mn(document.body,()=>{try{f?.themeChanged?.()}catch(S){console.error(`[${o}] Viewer themeChanged failed:`,S)}}),window.__sidecarReady=!0,ge(),na(rr,P.getConversationId),console.log(`[${o}] Viewer runner initialised.`)}import{css as Im,html as Pl,LitElement as Dm,nothing as _m}from"lit";import{customElement as Nm,state as $l}from"lit/decorators.js";import{ContextProvider as mo}from"@lit/context";import{createContext as no}from"@lit/context";import{html as ot}from"lit";function v(r){return typeof r=="object"&&r!==null&&!Array.isArray(r)}function $(r){return r==null?!0:typeof r=="string"?r.trim()==="":Array.isArray(r)?r.length===0:v(r)?Object.keys(r).length===0:!1}function R(r,n){let e=typeof n=="string"?n.split("."):n,t=r;for(let o of e){if(!v(t)||!Object.prototype.hasOwnProperty.call(t,o))return;t=t[o]}return t}function ir(r){return/\s/.test(r)?r:r.replace(/(?<=[a-z]{2})(?=[A-Z][a-z])|(?<=[a-z]{3})(?=[A-Z]{2,}(?![a-z]))/g," ")}function ve(r){return typeof r=="number"&&Number.isFinite(r)?r:null}var Yl=new Intl.NumberFormat("en-US",{maximumFractionDigits:6,useGrouping:!1}),Ql=ot`<span class="empty">—</span>`,Zl=ot`<span class="bool yes" role="img" aria-label="Yes"
  ><agys-icon name="check" size="sm"></agys-icon
></span>`,ec=ot`<span class="bool no" role="img" aria-label="No"
  ><agys-icon name="close" size="sm"></agys-icon
></span>`;function ca(r){return r===1?"1 item":`${r} items`}function T(r){if(r==null)return"";if(typeof r=="string")return r.trim()===""?"":r;if(typeof r=="boolean")return r?"Yes":"No";if(typeof r=="number")return Yl.format(r);if(Array.isArray(r)){if(r.some(e=>v(e)))return ca(r.length);let n=[];for(let e of r){let t=T(e);t!==""&&n.push(t)}return n.join(", ")}return v(r)?Object.keys(r).length===0?"":JSON.stringify(r):String(r)}var la=new WeakMap;function tc(r){let n=la.get(r);if(n)return n;let e=[],t=o=>{for(let a of o)a.kind==="group"?t(a.children):e.push({steps:a.id.split("."),label:a.label,counts:a.type==="array"||a.type==="list"})};return t(r.children),la.set(r,e),e}function _e(r,n){let e=[];for(let t of tc(n)){let o=R(r,t.steps);if(t.counts&&Array.isArray(o)){o.length>0&&e.push(`${t.label}: ${o.length}`);continue}let a=T(o);a!==""&&e.push(a)}return e.join(" \xB7 ")}function at(r,n){return $(r)?Ql:n==="enum"?ot`<span class="badge">${T(r)}</span>`:n==="boolean"&&typeof r=="boolean"?r?Zl:ec:n==="number"&&typeof r=="number"?ot`<span class="num">${T(r)}</span>`:n==="array"&&Array.isArray(r)?ot`<span class="count">${ca(r.length)}</span>`:T(r)}var da=3,rc=20;function In(r){return $(r)?null:typeof r=="number"?"number":typeof r=="boolean"?"boolean":Array.isArray(r)?"array":v(r)?"object":"string"}function Vn(r){return r==="array"?"list":r}function cr(r){let n=new Map,e=new Set,t=!1;for(let o of r)if(v(o)){t=!0;for(let[a,i]of Object.entries(o)){let s=In(i),l=n.get(a);l==null?n.set(a,s):s!==null&&s!==l&&e.add(a)}}return t?Array.from(n,([o,a])=>({path:o,label:ir(o),type:a===null||e.has(o)?"string":Vn(a)})):null}function nc(r,n){let e=/^#\/(?:\$defs|definitions)\/(.+)$/.exec(r),t=e?n[e[1]]:void 0;return v(t)?t:null}function oc(r){return r.type==="null"||r.type==="none"}function ac(r,n){let e=r.$ref;if(typeof e=="string")return nc(e,n);if("type"in r||"enum"in r||"properties"in r||"items"in r)return null;for(let t of["anyOf","oneOf","allOf"]){let o=r[t];if(Array.isArray(o)){let a=o.filter(i=>v(i)&&!oc(i));return a.length===1?a[0]:null}}return null}function sr(r,n){let e=r,t=new Set([e]);for(let o=0;o<rc;o++){let a=ac(e,n);if(a===null||t.has(a))break;t.add(a),e=a}return e}function ic(r){return Array.isArray(r)?r.find(n=>typeof n=="string"&&n!=="null"):typeof r=="string"?r:void 0}function Dn(r){if(Array.isArray(r.enum))return"enum";switch(ic(r.type)){case"integer":case"number":return"number";case"boolean":return"boolean";case"array":return"array";case"object":return"object";default:return v(r.properties)?"object":v(r.items)?"array":"string"}}function sc(r){let n=r.enum;return Array.isArray(n)?n.filter(e=>typeof e=="string"&&e!==""):[]}function lc(r,n){let e=r.title;return typeof e=="string"&&e!==""?e:ir(n)}function lr(r){return r.length>0?{children:r}:{}}function cc(r,n,e,t,o){let a=t?`${t}.${r}`:r,i=sr(n,e),s=Dn(i),l={path:a,label:lc(n,r),type:s};if(s==="enum")return{...l,enumValues:sc(i)};if(s==="object")return o>0?{...l,...lr(_n(i,e,a,o-1))}:l;if(s!=="array"||!v(i.items))return l;let c=sr(i.items,e),d=Dn(c);return d!=="object"||o<=0?{...l,itemType:d}:{...l,itemType:d,...lr(_n(c,e,"",o-1))}}function _n(r,n,e,t){let o=r.properties;if(!v(o))return[];let a=[];for(let[i,s]of Object.entries(o))v(s)&&a.push(cc(i,s,n,e,t));return a}function ua(r){let n={...v(r.definitions)?r.definitions:{},...v(r.$defs)?r.$defs:{}},e=sr(r,n);return Dn(e)==="array"&&v(e.items)&&(e=sr(e.items,n)),_n(e,n,"",da).filter(t=>t.path!=="provenance")}function Nn(r,n,e,t=!1){if(v(n))for(let[o,a]of Object.entries(n)){if(t&&o==="provenance")continue;let i=r.get(o);i===void 0&&(i={key:o,type:null,itemType:null,fields:new Map},r.set(o,i)),dc(i,a,e)}}function dc(r,n,e){let t=In(n);if(t!==null){if(r.type??=t,r.type==="object"){e>0&&Nn(r.fields,n,e-1);return}if(!(r.type!=="array"||!Array.isArray(n)))for(let o of n){let a=In(o);a!==null&&(r.itemType??=a,r.itemType==="object"&&e>0&&Nn(r.fields,o,e-1))}}}function On(r,n){return Array.from(r.values(),e=>{let t=n?`${n}.${e.key}`:e.key,o={path:t,label:ir(e.key),type:e.type??"string"};return e.type==="object"?{...o,...lr(On(e.fields,t))}:e.type!=="array"||e.itemType===null?o:e.itemType==="object"?{...o,itemType:e.itemType,...lr(On(e.fields,""))}:{...o,itemType:e.itemType}})}function pa(r,n=500){let e=new Map,t=Math.min(r.length,n);for(let o=0;o<t;o++)Nn(e,r[o],da,!0);return On(e,"")}var uc=/^(?:\/|[A-Za-z]:[\\/]|\\\\)/;function it(r){return r.replace(/\\/g,"/")}function dr(r){return r.includes("/")||r.includes("\\")||/^[A-Za-z]:/.test(r)}function ur(r){return uc.test(r)}function pr(r){let n=Math.max(r.lastIndexOf("/"),r.lastIndexOf("\\"));return n>=0?r.slice(n+1):r}var pc=[["pdf",[".pdf"]],["sheet",[".csv",".tsv",".xlsx",".xls"]],["markdown",[".md",".markdown"]],["text",[".txt",".xml",".html",".htm",".tex"]],["word",[".docx",".doc",".rtf"]],["image",[".png",".jpg",".jpeg",".gif",".webp",".svg",".ico"]]];function Dt(r){let n=r?.trim().toLowerCase()??"";if(n==="")return"other";for(let[e,t]of pc)if(t.some(o=>n.endsWith(o)))return e;return"other"}function de(r){return Dt(r)==="pdf"}function st(r){return Dt(r)==="sheet"}function ha(r){return Dt(r)==="image"}function hr(r){let n=Dt(r);return n==="markdown"||n==="text"}function ma(r){let n=r?.trim().toLowerCase()??"";return n.endsWith(".xml")||n.endsWith(".xml.parsed.txt")?"xml":n.endsWith(".html")||n.endsWith(".htm")||n.endsWith(".html.parsed.txt")||n.endsWith(".htm.parsed.txt")?"html":""}function zn(r){return/(?:^|\/)processed\/unpacked\//i.test(r)}function mr(r){if(!r||Dt(r)!=="word")return null;let n=it(r.trim()),e=n.lastIndexOf("/"),t=n.slice(e+1),o=/(?:^|\/)processed\/(?=unpacked\/)/i.exec(n);if(o){let i=o.index+o[0].length;return`${n.slice(0,i)}${t}.parsed.txt`}return`${n.slice(0,e+1).replace(/(^|\/)(?:tables|supplementary|supp)\/$/i,"$1")}processed/${t}.parsed.txt`}var ya="verbatim_source_text",va="local_file_path",ba="local_pdf_path",hc=6;function Z(r){if(typeof r!="string")return null;let n=r.trim();return n===""?null:n}function ue(r,...n){for(let e of n){let t=Z(r[e]);if(t!==null)return t}return null}function fr(r){if(typeof r=="number")return Number.isInteger(r)&&r>=1?r:null;if(typeof r=="string"&&/^\d+$/.test(r.trim())){let n=Number(r.trim());return Number.isSafeInteger(n)&&n>=1?n:null}return null}function fa(r){if(!v(r))return null;let n=r.x,e=r.y,t=r.width,o=r.height;if(typeof n!="number"||typeof e!="number"||typeof t!="number"||typeof o!="number"||!Number.isFinite(n)||!Number.isFinite(e)||!Number.isFinite(t)||!Number.isFinite(o))return null;let a=Math.min(1,Math.max(0,n)),i=Math.min(1,Math.max(0,e)),s=Math.min(1-a,Math.max(0,t)),l=Math.min(1-i,Math.max(0,o));return s<=0||l<=0?null:{x:a,y:i,width:s,height:l}}function wa(r){let n=v(r.table_locator)?r.table_locator:r.locator,e=v(n)?n:{},t=Z(e.sheet_name)??Z(r.sheet_name),o=fr(e.row_index)??fr(r.row_index),a=e.cell_coordinates,i={};if(v(a))for(let[s,l]of Object.entries(a)){let c=Z(l);c!==null&&(i[s]=c)}return t===null&&o===null&&Object.keys(i).length===0?null:{sheetName:t,rowIndex:o,cellCoordinates:i}}function mc(r){if(!r)return null;let n=[];r.sheetName&&n.push(r.sheetName),r.rowIndex!==null&&n.push(`row ${r.rowIndex}`);let e=Object.values(r.cellCoordinates);if(e.length>0){let t=e.slice(0,hc),o=e.length-t.length;n.push(o>0?`${t.join(", ")}, +${o} more`:t.join(", "))}return n.length>0?n.join(" \xB7 "):null}function Hn(r){return fr(r.page_number)??fr(r.pageNumber)}function Bn(r){if(!v(r))return null;let n=ue(r,"file_path","FilePath"),e=ue(r,"target_text","targetText","TargetText"),t=ue(r,"figure_label","Figure"),o=t??Z(r.Table),a=Hn(r),i=ue(r,"source_type","SourceType"),s=Z(r.type)?.toLowerCase()==="image"||i?.toLowerCase()==="pdf_figure",l=Z(r.paper_id),c=Z(r.comment),d=wa(r),u=[],h=r.rects;if(Array.isArray(h))for(let g of h){let f=fa(g);f!==null&&u.push(f)}if(u.length===0){let g=fa(r.box);g!==null&&u.push(g)}let m=s&&(t!==null||a!==null||u.length>0);return!e&&!n&&!l&&!m?null:{quote:e??"",sourceFile:n,pdfFile:de(n)?n:null,sectionLabel:o,isFigure:s,pageNumber:a,rects:u,sourceType:i,tableLocator:d,paperId:l,comment:c}}function xa(r){return r===ya||r===va||r===ba}function Sa(r){let n=Z(r[ya]),e=Z(r[va]),t=Z(r[ba]),o=de(t)?t:null,a=n!==null||e!==null||t!==null,i=r.provenance??r.Provenance,s=[];for(let d of Array.isArray(i)?i:[i]){let u=a&&v(d)?{...d,target_text:ue(d,"target_text","targetText","TargetText")??n??void 0,targetText:void 0,file_path:ue(d,"file_path","FilePath")??e??t??void 0}:d,h=Bn(u);if(h===null)continue;let m=h.sourceFile??e??t,g=h.pdfFile??(de(m)?m:st(m)?null:o);s.push({...h,quote:h.quote||n||"",sourceFile:m,pdfFile:g})}if(s.length>0)return s;let l=Bn({target_text:n,file_path:e??t});if(!l)return[];let c=l.pdfFile??(st(l.sourceFile)?null:o);return[{...l,pdfFile:c}]}function ka(r){let n=new Map,e=r.provenance??r.Provenance,t=v(e)?e.fields:void 0;if(!v(e)||!v(t))return n;let o=ue(e,"file_path","FilePath"),a=wa(e),i=ue(e,"source_type","SourceType"),s={paper_id:e.paper_id,source_type:i,type:e.type},l=Hn(e),c={...s,page_number:l,sheet_name:a?.sheetName,row_index:a?.rowIndex};for(let[d,u]of Object.entries(t)){if(!v(u)||$(u))continue;let h=ue(u,"file_path","FilePath"),m=Hn(u),g=ue(u,"source_type","SourceType"),f=h===null||h===o,b=Bn({...f?c:s,...u,source_type:g??i,page_number:m??(f?l:null),pageNumber:void 0,file_path:h??o});b!==null&&n.set(d,{...b,field:d})}return n}function ke(r,n){let e=r.fieldSources;if(!e||e.size===0)return;let t=e.get(n);if(t!==void 0)return t;let o=n.lastIndexOf(".");for(;o>0;){let a=e.get(n.slice(0,o));if(a!==void 0)return a;o=n.lastIndexOf(".",o-1)}}function Un(r,n,e){if(n.kind==="leaf"){if($(R(r.record,n.id)))return!1;let t=ke(r,n.id);return t!==void 0&&Ne(t,"")!==null&&e(t)}return n.children.some(t=>Un(r,t,e))}function Ra(r,n){return Un(r,n,()=>!0)}function Ca(r,n,e){return e!==null&&Un(r,n,t=>t.field===e)}function ga(r,n){return n.kind==="group"?_e(r.record,n):T(R(r.record,n.id))}function fc(r,n){let e=n.parentId?.length??0,t=n.id;for(;t.length>e;){let o=r.fieldSources.get(t);if(o!==void 0)return o;let a=t.lastIndexOf(".");if(a<0)break;t=t.slice(0,a)}}function Ta(r,n){let e=[],t=i=>{let s=fc(r,i),l=s?ga(r,i):"";s&&l!==""&&e.push({label:i.pathLabel,valueText:l,source:s}),i.kind==="group"&&i.children.forEach(t)};if(t(n),e.length>0)return e;let o=ke(r,n.id),a=ga(r,n);return o&&a!==""?[{label:n.pathLabel,valueText:a,source:o}]:[]}function Ea(r){return{quote:"",sourceFile:r,pdfFile:de(r)?r:null,sectionLabel:null,pageNumber:null,rects:[],sourceType:null,tableLocator:null,paperId:null,comment:null}}function Ne(r,n){let e=r.sourceFile,t=r.pdfFile??(de(e)?e:null),o=hr(e)?e:mr(e),a=st(e)?e:null;return!t&&!o&&!a?null:{quote:r.quote,pdfFile:t,textFile:o,tableFile:a,label:n,pageNumber:r.pageNumber??null,rects:r.rects??[],isFigure:r.isFigure===!0,tableLocator:r.tableLocator??null,...r.field?{field:r.field}:{}}}var gc=new Map([["pdf_text","PDF text"],["pdf_table","PDF table"],["pdf_figure","Figure"],["supplement_table","Supplement table"],["supplement_text","Supplement text"],["xml_text","XML text"]]),yc="Whole row";function gr(r){let n=gc.get(r.sourceType?.toLowerCase()??"")??(r.isFigure?"Figure":null),e=r.pdfFile!==null&&r.pageNumber!==null?`p. ${r.pageNumber}`:null,t=r.sourceFile??"",o=pr(t),a=r.tableLocator,i=mc(a&&a.sheetName===o?{...a,sheetName:null}:a);return[n,e,i,r.sectionLabel].filter(s=>s!==null)}function vc(r,n,e){let t=e,o=n.byId.get(e);if(o===void 0){let s=`${e}.`;for(let[l,c]of n.byId)if(l.startsWith(s)){t=l,o=c;break}}let a=o?.pathLabel??e,i=o?.kind==="group"?_e(r.record,o):T(R(r.record,t));return{columnLabel:a,valueText:i}}function Pa(r,n){let e=r.fieldSources.size===0?r.sources:r.sources.filter(o=>o.quote!==""||o.rects.length>0),t=e.map(o=>({label:yc,source:o}));for(let[o,a]of r.fieldSources)if(!(a.quote!==""&&e.some(s=>s.quote===a.quote&&s.sourceFile===a.sourceFile&&s.pageNumber===a.pageNumber))){let{columnLabel:s,valueText:l}=vc(r,n,o);t.push({label:s,...l?{valueText:l}:{},source:a})}return t}function $a(r){let n=Sa(r),e=ka(r);if(!Object.prototype.hasOwnProperty.call(r,"provenance"))return{plain:r,sources:n,fieldSources:e};let t={};for(let[o,a]of Object.entries(r))o!=="provenance"&&(t[o]=a);return{plain:t,sources:n,fieldSources:e}}var bc=new Intl.Collator("en",{numeric:!0,sensitivity:"base"});function qn(r,n){return bc.compare(r,n)}function ee(r){return r.arrayPaths.length>0}function Oe(r){return String(r.index)}function La(r){return r.map((n,e)=>{let{plain:t,sources:o,fieldSources:a}=$a(n),i=[];Ma(t,"",i);let s=xc([...o,...a.values()]),l=Aa(t);return{index:e,record:t,sources:o,fieldSources:a,searchText:s?`${l}
${s}`:l,arrayPaths:i}})}function wc(r){return r.find(n=>!$(n))}function Ma(r,n,e){if(v(r))for(let t of Object.keys(r)){let o=n?`${n}.${t}`:t,a=r[t];Array.isArray(a)?v(wc(a))&&e.push(o):v(a)&&Ma(a,o,e)}}function Aa(r){let n=[];return Wn(r,n),n.join(`
`).toLowerCase()}function xc(r){let n=[];for(let e of r){for(let a of[e.quote,e.comment,e.paperId])a&&n.push(a);let t=e.sourceFile,o=t?pr(t):"";o&&n.push(o)}return n.join(`
`).toLowerCase()}function Wn(r,n){if(r!=null)if(Array.isArray(r))for(let e of r)Wn(e,n);else if(v(r))for(let e of Object.values(r))Wn(e,n);else{let e=String(r);e!==""&&n.push(e)}}function Ia(r,n){let e=n.trim().toLowerCase();return e===""||Aa(r).includes(e)}function Da(r,n){let e=new Set(r.arrayPaths),t=[];for(let o of n.leaves)e.delete(o.id)&&t.push(Fa(r.record,o.id,o));for(let o of e)t.push(Fa(r.record,o,void 0));return t}function Fa(r,n,e){let t=R(r,n),o=Array.isArray(t)?t:[],a=e?.itemColumns;return{path:n,title:e?.pathLabel??n,items:o,columns:a&&a.length>0?a:cr(o)??[]}}function _a(r,n,e){let t=r.map((s,l)=>({index:l,item:s})),o=new Set(e.map(s=>s.path)),a=n.filter(s=>o.has(s.id));if(a.length===0)return t;let i=t.map(s=>a.map(l=>Sc(R(s.item,l.id))));return t.sort((s,l)=>{for(let c=0;c<a.length;c++){let d=kc(i[s.index][c],i[l.index][c],a[c].desc);if(d!==0)return d}return s.index-l.index})}function Sc(r){if(!$(r))return typeof r=="number"||typeof r=="boolean"?r:Na(r)}function kc(r,n,e){if(r===void 0||n===void 0)return r===n?0:r===void 0?1:-1;let t;return typeof r=="number"&&typeof n=="number"?t=r<n?-1:r>n?1:0:typeof r=="boolean"&&typeof n=="boolean"?t=Number(r)-Number(n):t=qn(String(r),String(n)),e?-t:t}function Na(r){return Array.isArray(r)?r.map(Na).join(", "):v(r)?JSON.stringify(r):r==null?"":String(r)}var _t="__index",Jn="__expand",Xn="__source",Gn="__summary:",Rc=30,be={roots:[],leaves:[],groups:[],byId:new Map,hasExpandableRows:!1};function Nt(r){return Gn+r}function vr(r){return r.startsWith(Gn)?r.slice(Gn.length):null}function yr(r){return typeof r=="string"?r:typeof r=="object"?JSON.stringify(r):String(r)}function Cc(r){if(!Array.isArray(r))return $(r)?void 0:yr(r);let n=[];for(let e of r)$(e)||n.push(yr(e));return n.length>0?n.join(", "):void 0}function za(r,n){let e=r.split(".");switch(n){case"array":return t=>{let o=R(t,e);return Array.isArray(o)&&o.length>0?o.length:void 0};case"list":return t=>Cc(R(t,e));case"object":return t=>{let o=R(t,e);return $(o)?void 0:yr(o)};default:return t=>{let o=R(t,e);return $(o)?void 0:o}}}var Kn=new WeakMap;function Ha(r){let n=Kn.get(r);return n||(n=za(r.id,r.type),Kn.set(r,n)),n}function jn(r){return r.type==="object"&&(r.children?.length??0)>0}function Ba(r,n){let e=[];for(let t of r){let o=n?`${n} / ${t.label}`:t.label;jn(t)?e.push(...Ba(t.children,o)):e.push({path:t.path,label:o,type:Vn(t.type)})}return e}function*Tc(r,n){let e=r.split(".");for(let t of n){let o=R(t,e);Array.isArray(o)&&(yield*o)}}function Ec(r,n){if(r.children&&r.children.length>0)return Ba(r.children,"");if(r.itemType!==void 0&&r.itemType!=="object")return null;let e=cr(Tc(r.path,n));return e||(r.itemType==="object"?[]:null)}function Pc(r,n){let e=new Set;for(let t of r){let o=n(t);if(o!==void 0&&(e.add(yr(o)),e.size>Rc))return!1}return!0}function $c(r,n,e){switch(r){case"enum":case"boolean":return"values";case"number":case"array":return"range";default:return Pc(n,e)?"values":"text"}}function Fc(r,n,e,t,o,a=!1){let i,s=null;r.type==="array"?(s=Ec(r,o),i=s?"array":"list"):i=r.type;let l=za(r.path,i),c={kind:"leaf",id:r.path,label:n,pathLabel:e,type:i,filterKind:$c(i,o,l),...i==="enum"&&r.enumValues?{enumValues:[...r.enumValues]}:{},...s?{itemColumns:s}:{},parentId:t,...a?{hiddenByDefault:!0}:{}};return Kn.set(c,l),c}function Ua(r,n,e,t,o){let a=[r.label],i=r;for(;jn(i)&&i.children.length===1;)i=i.children[0],a.push(i.label);let s=a.join(" \u203A "),l=e===null?s:`${e} / ${s}`;if(!jn(i))return Fc(i,s,l,n,t,o(i.path));let c=i.path;return{kind:"group",id:c,label:s,pathLabel:l,summaryId:Nt(c),children:i.children.map(d=>Ua(d,c,l,t,o)),parentId:n}}function Wa(r,n){let e=n.map(d=>d.record),t=n.some(d=>d.sources.length>0),o=d=>t&&xa(d),a=r.map(d=>Ua(d,null,null,e,o)),i=[],s=[],l=new Map,c=d=>{for(let u of d)l.set(u.id,u),u.kind==="group"?(s.push(u),c(u.children)):i.push(u)};return c(a),{roots:a,leaves:i,groups:s,byId:l,hasExpandableRows:n.some(ee)}}function Ve(r){return r.kind==="leaf"?[r]:r.children.flatMap(Ve)}function qa(r,n){return Ha(r)(n)}function Ga(r,n){let e=new Set(n.hiddenColumns),t=new Set(n.expandedGroups),o={};for(let{id:i}of ze(r))o[i]=!0;let a=(i,s)=>{if(i.kind==="leaf"){let d=!e.has(i.id);return o[i.id]=d&&s,d}let l=t.has(i.id),c=!1;for(let d of i.children)a(d,s&&l)&&(c=!0);return o[i.summaryId]=s&&!l&&c,c};for(let i of r.roots)a(i,!0);return o}var Lc={values:"valueSet",text:"includesString",range:"inNumberRange"};function Yn(r){return Lc[r]}function Mc(r){let n=Ha(r),e=r.type==="number"||r.type==="boolean"||r.type==="array";return{id:r.id,header:r.label,accessorFn:t=>n(t.record),sortFn:e?"basic":"alphanumeric",filterFn:Yn(r.filterKind),sortUndefined:"last",enableGlobalFilter:!1,meta:{role:"leaf",node:r}}}function Ac(r){return{id:r.summaryId,header:r.label,accessorFn:n=>_e(n.record,r)||void 0,sortFn:"alphanumeric",sortUndefined:"last",enableColumnFilter:!1,enableGlobalFilter:!1,enableHiding:!1,meta:{role:"summary",node:r}}}function Ka(r){return r.kind==="leaf"?Mc(r):{id:r.id,header:r.label,columns:[Ac(r),...r.children.map(Ka)],meta:{role:"group",node:r}}}var Oa={id:_t,header:"#",accessorFn:r=>r.index+1,sortFn:"basic",enableColumnFilter:!1,enableGlobalFilter:!0,enableHiding:!1,meta:{role:"index"}},Ic={id:Jn,header:"",enableSorting:!1,enableColumnFilter:!1,enableGlobalFilter:!1,enableHiding:!1,meta:{role:"expand"}},Va={id:Xn,header:"Source",enableSorting:!1,enableColumnFilter:!1,enableGlobalFilter:!1,enableHiding:!1,meta:{role:"source"}};function ze(r){return r.groups.length>0||r.hasExpandableRows?[Oa,Ic,Va]:[Oa,Va]}function ja(r){return[...ze(r),...r.roots.map(Ka)]}var Dc=["idle","running","ready","error"],_c=["working","waiting","idle","background","stalled","done","error"],Ja=["search","retrieve","extract","validate"],Nc=["pending","running","complete","skipped","error"],Ot=[50,100,250,"all"];function Qn(r,n){return r.includes(n)}function V(r){return typeof r=="object"&&r!==null&&!Array.isArray(r)?r:null}function Re(r){return typeof r=="string"&&r!==""?r:null}function Ce(r){return typeof r=="number"&&Number.isFinite(r)?r:null}function br(r,n){return Qn(r,n)?n:null}function wr(r,n){if(!Array.isArray(r))return[];let e=[];for(let t of r){let o=n(t);o!==null&&e.push(o)}return e}function Xa(r){let n=V(r);return n?{revision:Ce(n.revision)??0,dataFile:Re(n.dataFile),dataFiles:wr(n.dataFiles,Re),inputsFile:Re(n.inputsFile),schemaFile:Re(n.schemaFile),status:br(Dc,n.status)??"ready",message:Re(n.message)}:null}function Ya(r){return r?.dataFile??r?.dataFiles[0]??null}function Zn(r,n){let e=new Set,t=[];for(let o of[r,...n]){let a=o?.trim();if(!a)continue;let i=a.replace(/\\/g,"/").replace(/^\.\//,"");e.has(i)||(e.add(i),t.push(a))}return t}function Oc(r,n){let e=V(r)??{};return{name:n,status:br(Nc,e.status)??"pending",done:Ce(e.done),total:Ce(e.total),unit:e.unit==="papers"?"papers":null}}function Qa(r){let n=V(r);if(!n)return null;let e=Ce(n.revision),t=br(_c,n.status),o=Re(n.startedAt),a=Re(n.updatedAt);if(e===null||!t||!o||!a||!Array.isArray(n.stages))return null;let i=wr(n.stages,V),s=V(n.subagents),l=Ce(s?.launched),c=Ce(s?.finished);return{revision:e,startedAt:o,updatedAt:a,status:t,currentStage:br(Ja,n.currentStage),stages:Ja.map(d=>Oc(i.find(u=>u.name===d),d)),papersTotal:Ce(n.papersTotal),dataMtime:Ce(n.dataMtime),subagents:l!==null&&c!==null?{launched:l,finished:c}:null,lastAgentUpdateAt:Re(n.lastAgentUpdateAt)}}function Za(r,n){return r!==null&&n!==null&&r.revision===n.revision?r:null}function ei(r,n){return r?.status==="ready"||r?.status==="error"?r.status:n?n.status==="done"?"ready":"running":r?.status??"idle"}function Vt(r,n){let e=V(r)??{},t=Xa(e.run),o=Za(Qa(n),t);return{revision:t?.revision??0,dataFile:Ya(t),dataFiles:t?.dataFiles??[],inputsFile:t?.inputsFile??null,schemaFile:t?.schemaFile??null,status:ei(t,o),message:t?.message??null,live:o}}function ti(r,n){return JSON.stringify({run:r.run??null,view:r.view??null,conversationId:n})}function ri(r,n,e,t){return[r,n.revision,e,t.join(","),n.schemaFile,n.inputsFile,n.status,n.live?.dataMtime].map(o=>o==null?"":String(o)).join(":")}var Te={search:"",sorting:[],columnFilters:[],columnOrder:[],hiddenColumns:[],expandedGroups:[],pageSize:"all"};function He(r){let n=r.leaves.filter(e=>e.hiddenByDefault).map(e=>e.id);return n.length===0?Te:{...Te,hiddenColumns:n}}function to(r){return Array.isArray(r)?r:null}function Vc(r){return Qn(Ot,r)}function zc(r){return Array.isArray(r)&&r.length>0&&r.every(n=>typeof n=="string")}function Hc(r){return Array.isArray(r)&&r.length===2&&r.every(n=>n===null||ve(n)!==null)&&(r[0]!==null||r[1]!==null)}function Bc(r,n){switch(n){case"values":return zc(r)?[...r]:null;case"text":return typeof r=="string"&&r.trim()!==""?r:null;case"range":return Hc(r)?[r[0],r[1]]:null;default:return null}}function Uc(r,n){if(r===_t)return!0;let e=vr(r);return e===null?n.byId.get(r)?.kind==="leaf":n.byId.get(e)?.kind==="group"}function Wc(r,n){let e=to(r);if(!e)return Te.sorting;let t=new Set,o=[];for(let a of e){if(!v(a))continue;let i=a.id,s=a.desc;typeof i=="string"&&typeof s=="boolean"&&!t.has(i)&&Uc(i,n)&&(t.add(i),o.push({id:i,desc:s}))}return o}function qc(r,n){let e=to(r);if(!e)return Te.columnFilters;let t=new Set,o=[];for(let a of e){if(!v(a))continue;let i=a.id;if(typeof i!="string"||t.has(i))continue;let s=n.byId.get(i);if(s?.kind!=="leaf")continue;let l=Bc(a.value,s.filterKind);l!==null&&(t.add(i),o.push({id:i,value:l}))}return o}function eo(r,n,e){let t=to(r);if(!t)return e;let o=new Set;for(let a of t)typeof a=="string"&&n(a)&&o.add(a);return[...o]}function Gc(r,n){let e=He(n);if(!v(r))return e;let t=s=>n.byId.get(s)?.kind==="leaf",o=s=>n.byId.get(s)?.kind==="group",a=r.search,i=r.pageSize;return{search:typeof a=="string"?a:e.search,sorting:Wc(r.sorting,n),columnFilters:qc(r.columnFilters,n),columnOrder:eo(r.columnOrder,s=>n.byId.has(s),e.columnOrder),hiddenColumns:eo(r.hiddenColumns,t,e.hiddenColumns),expandedGroups:eo(r.expandedGroups,o,e.expandedGroups),pageSize:Vc(i)?i:e.pageSize}}function ro(r,n){try{return Gc(r,n)}catch{return He(n)}}function xr(r){return r==="all"?Number.MAX_SAFE_INTEGER:r}function ni(r,n){return typeof r=="function"?r(n):r}var Kc={rows:[],columns:be,inputs:[],spec:Vt(null,null),isLoading:!1,errorMessage:null,resultStatus:null,papers:[]},oo={pageIndex:0,visibleRecordCount:0,expanded:{},subSorting:{},tableSource:null},ao={data:Kc,view:Te,session:oo},G=no("curated-dataset"),Sr=no("curated-dataset-update"),_=no("curated-dataset-file-access");function zt(r,n,e){let t=new URL(n,r);for(let[o,a]of Object.entries(e))t.searchParams.set(o,a);return t.href}function Ht(r,n,e){return dr(e)?zt(r,"./api/workspace-file",{conversationId:n,filepath:e}):zt(r,"./api/artifact",{conversationId:n,filename:e})}async function jc(r,n,e){let t=Ht(r,n,e),o;try{let a=await O(t,{cache:"no-store"});if(!a.ok){if(a.status===404)return console.warn(`[CuratedDatasetViewer] Artifact not found: ${e}`),{data:null,error:{message:`File not found: ${e}`,errorType:"validation",status:404}};let i=`HTTP ${a.status}: ${a.statusText}`;return console.error(`[CuratedDatasetViewer] Failed to fetch artifact "${e}": ${i}`),{data:null,error:{message:i,errorType:"network",status:a.status}}}o=await a.text()}catch(a){let i=a instanceof Error?a.message:String(a);return console.error(`[CuratedDatasetViewer] Failed to fetch artifact "${e}":`,a),{data:null,error:{message:i,errorType:"network"}}}try{return{data:JSON.parse(o)}}catch(a){let i=a instanceof Error?a.message:String(a);return console.error(`[CuratedDatasetViewer] Failed to parse artifact "${e}":`,a),{data:null,error:{message:`not valid JSON (${i})`,errorType:"validation"}}}}async function Jc(r,n,e){let t=Ht(r,n,e);try{let o=await O(t,{cache:"no-store"});return o.ok?await o.text():null}catch{return null}}function oi(r,n){return{json:e=>jc(r,n,e),text:e=>Jc(r,n,e)}}var Xc=8,Bt=5*1024*1024,ai=40*1024*1024,Rr=20*1024*1024,io={files:[]},A={fetchText:async()=>null,fetchBinary:async()=>null,openUrl:()=>null,saveExport:async()=>{throw new Error("File access is not configured")},resolvePath:r=>r,absolutePath:async()=>null,displayPath:r=>Cr(r),textCompanion:async()=>null,listPaperFiles:async()=>io};function Be(r){return it(r.trim()).replace(/^(?:\.\/)+/,"")}function Yc(r,n){let e=`${n}/`;return r.startsWith(e)?!0:/^[A-Za-z]:(?:\/|$)/.test(n)&&r.toLowerCase().startsWith(e.toLowerCase())}var Qc=/^.*\/brain\/[^/]+(?:\/(?:scratch|\.user_uploaded))?(?:\/|$)/,ii=/^(?:scratch|\.user_uploaded)(?:\/|$)/,Zc=/^.*\/(?=(?:data|papers)\/)/;function so(r){if(ur(r)){let e=Qc.exec(r);return e?r.slice(e[0].length):null}let n=ii.exec(r);return n?r.slice(n[0].length):r}function Cr(r,n=""){let e=Be(r);if(!e)return"";let t=Be(n).replace(/\/+$/,""),o=so(e);if(o===null&&ur(t)&&Yc(e,t))return e.slice(t.length+1)||e;let a=o;if(a===null){let s=Zc.exec(e);if(s&&s[0].length<e.length)a=e.slice(s[0].length);else return e}else if(!a)return e;let i=t?so(t):"";if(i&&a.startsWith(`${i}/`)){let s=a.slice(i.length+1);if(s)return s}return a}function si(r){if(!r)return"";let n=Be(r),e=n.lastIndexOf("/");return e>0?n.slice(0,e):""}var kr=class{constructor(n,e){this.getConversationId=n;this.baseUrl=e;this.cache=new Map;this.pathCache=new Map;this.companionCache=new Map;this.paperFilesCache=new Map;this.rootFallbackPaths=new Set;this.oversizedCacheKey=null;this.runRoot=""}setBaseUrl(n){this.baseUrl=n}setRunRoot(n){let e=Be(n).replace(/\/+$/,"");e!==this.runRoot&&(this.runRoot=e,this.rootFallbackPaths.clear())}resolvePath(n){let e=Be(n);if(!e||!this.runRoot||ur(e)||ii.test(e))return e;let t=`${this.runRoot}/`;if(e.startsWith(t))return e;let o=so(this.runRoot);return o&&e.startsWith(`${o}/`)?`${this.runRoot.slice(0,this.runRoot.length-o.length)}${e}`:`${t}${e}`}displayPath(n){return Cr(n,this.runRoot)}openUrl(n){let e=this.workspaceFileUrl(n);return e?this.withToken(e):null}workspaceFileUrl(n){let e=this.getConversationId(),t=Be(n),o=this.resolvePath(n);if(!e||!o)return null;let a=this.rootFallbackPaths.has(`${e}:${t}`)?t:o;return new URL(Ht(this.baseUrl,e,a))}async saveExport(n){let e=this.getConversationId();if(!e)throw new Error("No active conversation");let t=await this.uniqueExportFilename(e,n.filename),a=(await Pn({conversation_id:e,filename:t,...n.encoding==="base64"?{content:n.content}:{file:new Blob([n.content],{type:"text/csv;charset=utf-8"})}})).filename||t,i=await this.fetchPathOnce("./api/file-path",e,a);return{filename:a,path:i}}async uniqueExportFilename(n,e){let t=e.lastIndexOf("."),o=t>0?e.slice(0,t):e,a=t>0?e.slice(t):"";for(let i=0;;i++){let s=i===0?e:`${o}_${i}${a}`;if(!await this.fetchPathOnce("./api/file-path",n,s))return s}}withToken(n){try{let e=new URL(this.baseUrl).searchParams.get("token");e&&!n.searchParams.has("token")&&n.searchParams.set("token",e)}catch{}return n.href}absolutePath(n){return this.cached(this.pathCache,n,(e,t)=>this.fetchPathOnce("./api/file-path",e,t))}textCompanion(n){return this.cached(this.companionCache,n,(e,t)=>this.fetchPathOnce("./api/pdf-text",e,t))}listPaperFiles(n){let e=this.getConversationId(),t=n.filepath?.trim()??"",o=n.paperId?.trim()??"";if(!e||!t&&!o)return Promise.resolve(io);let a=t?this.resolvePath(t):"",i=`${e}:${a}:${o}`,s=this.paperFilesCache.get(i);if(s)return s;let l=(t?this.withRootFallback(e,t,c=>this.fetchPaperFilesOnce(e,c,o)):this.fetchPaperFilesOnce(e,"",o)).then(c=>((!c||!c.title&&!c.downloadSource)&&this.paperFilesCache.get(i)===l&&this.paperFilesCache.delete(i),c??io));return this.paperFilesCache.set(i,l),l}fetchText(n,e=Bt){let t=e===Bt?"":`${e}:`,o=this.cached(this.cache,n,(a,i)=>this.fetchTextOnce(a,i,e),t,(a,i)=>{i.length>Bt&&(this.oversizedCacheKey&&this.oversizedCacheKey!==a&&this.cache.delete(this.oversizedCacheKey),this.oversizedCacheKey=a)});for(;this.cache.size>Xc;){let a=this.cache.keys().next().value;if(a===void 0)break;a===this.oversizedCacheKey&&(this.oversizedCacheKey=null),this.cache.delete(a)}return o}fetchBinary(n,e=Rr){let t=this.getConversationId();return!t||!this.resolvePath(n)?Promise.resolve(null):this.withRootFallback(t,n,o=>this.fetchBinaryOnce(t,o,e))}clear(){this.cache.clear(),this.oversizedCacheKey=null,this.pathCache.clear(),this.companionCache.clear(),this.paperFilesCache.clear(),this.rootFallbackPaths.clear()}cached(n,e,t,o="",a){let i=this.getConversationId(),s=this.resolvePath(e);if(!i||!s)return Promise.resolve(null);let l=`${i}:${o}${s}`,c=n.get(l);if(c)return n.delete(l),n.set(l,c),c;let d=this.withRootFallback(i,e,u=>t(i,u)).then(u=>(n.get(l)===d&&(u===null?n.delete(l):a?.(l,u)),u));return n.set(l,d),d}async withRootFallback(n,e,t){let o=this.resolvePath(e),a=Be(e),i=await t(o);if(i!==null||o===a)return i;let s=await t(a);return s!==null&&this.rootFallbackPaths.add(`${n}:${a}`),s}async fetchPathOnce(n,e,t){try{let o=await O(zt(this.baseUrl,n,{conversationId:e,filepath:t}));if(!o.ok)return null;let a=await o.json();return typeof a.path=="string"&&a.path?a.path:null}catch{return null}}async fetchPaperFilesOnce(n,e,t){try{let o={conversationId:n};e&&(o.filepath=e),t&&(o.paperId=t);let a=await O(zt(this.baseUrl,"./api/paper-files",o));if(!a.ok)return null;let i=await a.json(),s=Array.isArray(i.files)?i.files.filter(d=>!!d&&typeof d.path=="string"&&typeof d.kind=="string"):[],l=typeof i.title=="string"&&i.title?i.title:void 0,c=typeof i.downloadSource=="string"&&i.downloadSource?i.downloadSource:void 0;return s.length===0&&!l&&!c?null:{files:s,...l?{title:l}:{},...c?{downloadSource:c}:{}}}catch{return null}}async fetchTextOnce(n,e,t){let o=await this.fetchBytes(n,e,t,a=>a.text());return o!==null&&o.length<=t?o:null}async fetchBinaryOnce(n,e,t){let o=await this.fetchBytes(n,e,t,a=>a.arrayBuffer());return o!==null&&o.byteLength<=t?o:null}async fetchBytes(n,e,t,o){try{let a=await O(Ht(this.baseUrl,n,e));if(!a.ok)return null;let i=a.headers.get("content-length");return i&&Number(i)>t?null:await o(a)}catch{return null}}};var ed=3;function co(r){return Array.isArray(r)?r:null}function uo(r){return typeof r=="string"?r===""?null:r:typeof r=="number"||typeof r=="boolean"?String(r):null}function li(r){if($(r))return"";if(Array.isArray(r)){let n=[];for(let e of r){let t=li(e);t!==""&&n.push(t)}return n.join(", ")}return typeof r=="object"?JSON.stringify(r):String(r)}function td(r,n){if(typeof n!="string")return!0;let e=n.trim().toLowerCase();return e===""?!0:li(r).toLowerCase().includes(e)}function rd(r,n){let e=co(n);if(!e||e.length===0)return!0;let t=uo(r);return t!==null&&e.includes(t)}function po(r){let n=co(r);if(!n||n.length!==2)return null;let e=ve(n[0]),t=ve(n[1]);return e===null&&t===null?null:e!==null&&t!==null&&e>t?[t,e]:[e,t]}function nd(r,n){let e=po(n);if(!e)return!0;if(typeof r!="number"||!Number.isFinite(r))return!1;let[t,o]=e;return(t===null||r>=t)&&(o===null||r<=o)}function lo(r,n){return Object.assign((e,t,o)=>r(e.getValue(t),o),{autoRemove:n})}var ho={valueSet:lo(rd,r=>!Array.isArray(r)||r.length===0),includesString:lo(td,r=>typeof r!="string"||r.trim()===""),inNumberRange:lo(nd,r=>po(r)===null)};function Tr(r,n){if(typeof n!="string")return!0;let e=n.trim().toLowerCase();return e===""||r.includes(e)}function Er(r,n,e){let t=[];for(let i of e.columnFilters){let s=n.byId.get(i.id);if(s?.kind!=="leaf")continue;let l=ho[Yn(s.filterKind)];l.autoRemove(i.value)||t.push(c=>l({getValue:()=>qa(s,c.record)},s.id,i.value))}if(!!Tr("",e.search)&&t.length===0)return r.length;let a=0;for(let i of r)Tr(i.searchText,e.search)&&t.every(s=>s(i))&&a++;return a}function od(r,n){let e=po(n);if(!e)return r;let[t,o]=e;return t!==null&&o!==null?`${r}: ${T(t)}\u2013${T(o)}`:t!==null?`${r} \u2265 ${T(t)}`:`${r} \u2264 ${T(o)}`}function ad(r,n){if(n.length===0)return r;let e=n.slice(0,ed).map(o=>typeof o=="string"?o:T(o)),t=n.length-e.length;return`${r}: ${e.join(", ")}${t>0?` +${t} more`:""}`}function ci(r,n){let e=n.byId.get(r.id),t=e?.pathLabel??r.id,o=r.value;if(typeof o=="string")return`${t} contains "${o.trim()}"`;let a=co(o);if(a){let s=e?.kind==="leaf"&&e.filterKind==="values";return a.length===2&&a.every(c=>c===null||typeof c=="number")&&!s?od(t,a):ad(t,a)}let i=T(o);return i===""?t:`${t}: ${i}`}var id=["search","sorting","columnFilters","pageSize"];function di(r,n){return Object.keys(n).filter(t=>r[t]!==n[t])}function sd(r,n){return r.spec.revision===n.spec.revision&&(r.activeDataFile??r.spec.dataFile)===(n.activeDataFile??n.spec.dataFile)}var Pr=class{constructor(n){this.host=n;this.state=ao;this.provider=new mo(this.host,{context:G,initialValue:this.state}),this.updateProvider=new mo(this.host,{context:Sr,initialValue:e=>{this.update(e)}}),this.fileAccessProvider=new mo(this.host,{context:_,initialValue:A})}setFileAccess(n){this.fileAccessProvider.setValue(n)}getState(){return this.state}setData(n,e){let t=this.state.data,o=e??this.state.view,a=!sd(t,n),i=n.rows!==t.rows,s=o!==this.state.view&&JSON.stringify(o)!==JSON.stringify(this.state.view),l=this.state.session;if(a||i||s){let c=Er(n.rows,n.columns,o);if(a||t.rows.length===0)l={...oo,visibleRecordCount:c};else{let d=o.pageSize==="all"?0:Math.max(0,Math.ceil(c/o.pageSize)-1),u=s?0:Math.min(this.state.session.pageIndex,d),h=n.rows.length<t.rows.length?null:this.state.session.tableSource;l={...this.state.session,pageIndex:u,visibleRecordCount:c,tableSource:h}}}this.commit({...this.state,data:n,view:o,session:l})}setView(n){let{data:e}=this.state;this.commit({...this.state,view:n,session:{...this.state.session,pageIndex:0,visibleRecordCount:Er(e.rows,e.columns,n)}})}update(n){let e=this.state,t=n.view?{...e.view,...n.view}:e.view,o=n.session?{...e.session,...n.session}:e.session,a=di(e.view,t);if(a.some(l=>id.includes(l))&&n.session?.pageIndex===void 0&&(o={...o,pageIndex:0}),a.includes("search")||a.includes("columnFilters")){let{rows:l,columns:c}=e.data;o={...o,visibleRecordCount:Er(l,c,t)}}let s=di(e.session,o);a.length===0&&s.length===0||(this.commit({...e,view:a.length?t:e.view,session:s.length?o:e.session}),a.length&&this.onViewChange?.(this.state))}reset(){this.commit(ao)}commit(n){this.state=n,this.provider.setValue(n),this.host.requestUpdate()}};import{customElement as ld,property as fo}from"lit/decorators";import{classMap as cd}from"lit/directives/class-map.js";var pe=class extends L{constructor(){super();this.value="";this.active=!1;this.disabled=!1;this.spacePressed=!1;this.onKeyDown=e=>{e.target!==this||this.disabled||(e.key==="Enter"?this.click():e.key===" "&&(e.preventDefault(),this.spacePressed=!0))};this.onKeyUp=e=>{e.key!==" "||!this.spacePressed||(this.spacePressed=!1,this.disabled||this.click())};this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0}),this.addEventListener("mousedown",e=>{this.disabled&&e.preventDefault()}),this.addEventListener("keydown",this.onKeyDown),this.addEventListener("keyup",this.onKeyUp),this.addEventListener("blur",()=>{this.spacePressed=!1})}static get observedAttributes(){return[...super.observedAttributes,"hidden"]}attributeChangedCallback(e,t,o){super.attributeChangedCallback(e,t,o),e==="hidden"&&this.requestUpdate("hidden",t!==null)}connectedCallback(){super.connectedCallback(),this.setAttribute("role","tab")}get bar(){let e=this.parentElement;return e?.localName==="agys-tabs"?e:null}willUpdate(){let e=this.bar;e&&(this.active=this.value===e.value),this.setAttribute("aria-selected",String(this.active)),this.disabled?this.setAttribute("aria-disabled","true"):this.removeAttribute("aria-disabled");let t=e?e.tabStop===this:this.active&&!this.disabled;this.tabIndex=t?0:-1}updated(e){if(e.has("value")||e.has("disabled")||e.has("hidden"))for(let t of this.bar?.tabs??[])t!==this&&t.requestUpdate()}get tabClasses(){return cd({tab:!0,selected:this.active,disabled:this.disabled})}render(){return E`<span class=${this.tabClasses}><slot></slot></span>`}};pe.styles=I`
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
  `,p([fo({reflect:!0})],pe.prototype,"value",2),p([fo({type:Boolean,reflect:!0})],pe.prototype,"active",2),p([fo({type:Boolean,reflect:!0})],pe.prototype,"disabled",2),pe=p([ld("agys-tab")],pe);import{customElement as dd,property as ud}from"lit/decorators";var lt=class extends L{constructor(){super();this.currentValue="";this.refreshTabs=()=>{for(let e of this.tabs)e.requestUpdate()};this.onKeyDown=e=>{let t=this.enabledTabs;if(t.length===0)return;let o=this.tabFor(e.target),a=o?t.indexOf(o):-1;a<0&&(a=t.findIndex(c=>c.value===this.value));let i=t.length-1,s=getComputedStyle(this).direction==="rtl",l;switch(e.key){case(s?"ArrowLeft":"ArrowRight"):l=t[a<i?a+1:0];break;case(s?"ArrowRight":"ArrowLeft"):l=t[a>0?a-1:i];break;case"Home":l=t[0];break;case"End":l=t[i];break;default:return}e.preventDefault(),this.select(l)&&l.focus()};this.addEventListener("click",e=>{let t=this.tabFor(e.target);t&&this.select(t)}),this.addEventListener("keydown",this.onKeyDown)}get value(){return this.currentValue}set value(e){this.currentValue=e,this.refreshTabs()}connectedCallback(){super.connectedCallback(),this.setAttribute("role","tablist")}get tabs(){return Array.from(this.children).filter(e=>e instanceof pe)}get tabStop(){let e=this.enabledTabs;return e.find(t=>t.value===this.value)??e[0]}get enabledTabs(){return this.tabs.filter(e=>!e.disabled&&!e.hidden)}tabFor(e){let t=e instanceof Element?e.closest("agys-tab"):null;return t?.parentElement===this?t:null}select(e){let t=this.value;if(e.value===t)return!0;this.value=e.value;let o=new Event("change",{bubbles:!0,cancelable:!0});return this.dispatchEvent(o)?!0:(this.value=t,!1)}render(){return E`<slot @slotchange=${this.refreshTabs}></slot>`}};lt.styles=I`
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
  `,p([ud({reflect:!0})],lt.prototype,"value",1),lt=p([dd("agys-tabs")],lt);import{consume as bi}from"@lit/context";import{css as yd,html as Lr,LitElement as vd,nothing as Mr}from"lit";import{customElement as bd,state as wi}from"lit/decorators.js";import{styleMap as wd}from"lit/directives/style-map.js";import{customElement as pd,property as go}from"lit/decorators";var Ee=class extends L{constructor(){super(...arguments);this.name="";this.filled=!1}connectedCallback(){super.connectedCallback(),this.setAttribute("aria-hidden","true")}render(){return this.name}};Ee.styles=I`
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
  `,p([go({type:String})],Ee.prototype,"name",2),p([go({type:String,reflect:!0})],Ee.prototype,"size",2),p([go({type:Boolean,reflect:!0})],Ee.prototype,"filled",2),Ee=p([pd("agys-icon")],Ee);var ui={search:"Search",retrieve:"Retrieve",extract:"Extract",validate:"Validate"},hd={search:"Find papers",retrieve:"Get full text",extract:"Extract records",validate:"Check the dataset"},pi={working:"Working",waiting:"Waiting for you",idle:"Agent idle",background:"Subagents running",stalled:"Stalled",done:"Done",error:"Error"};function hi(r,n,e){return e==="error"||n?"error":r.status}var md=120*1e3;function yo(r,n){return r===null||n===null||n<=0?null:Math.min(100,Math.max(0,Math.round(r/n*100)))}function mi(r){if(yo(r.done,r.total)===null)return null;let n=r.unit?` ${r.unit}`:"";return`${r.done} / ${r.total}${n}`}function fd(r,n,e){return r.stages.some(t=>t.status==="error")?null:e==="error"?r.currentStage??"validate":r.status==="done"&&n?"validate":null}function fi(r,n={}){let{loadError:e=null,runStatus:t,cellCoverage:o=null,coverageFileLabel:a}=n,i=fd(r,e,t);return r.stages.map(s=>{let l=mi(s),c=s.name==="validate"&&o!==null&&l===null,d=a?`${a}: `:"";return{name:s.name,title:ui[s.name],label:hd[s.name],status:s.name===i?"error":s.status,countText:c?`${o.percent}% cell sources`:l,...c?{countTitle:`${d}${o.sourced} / ${o.total} non-empty cells have a field source`}:{},percent:c?o.percent:yo(s.done,s.total)}})}function gi(r){if(!r||r.status==="done")return null;let n=r.stages.find(t=>t.name===r.currentStage)??r.stages.find(t=>t.status==="running");if(!n)return null;let e=yo(n.done,n.total);return e===null?null:{label:`${ui[n.name]} ${mi(n)}`,percent:e}}function vo(r,n){if(!r)return null;let e=Date.parse(r);if(!Number.isFinite(e))return null;let t=Math.max(0,Math.floor((n-e)/6e4));if(t<1)return"just now";if(t<60)return`${t} min ago`;let o=Math.floor(t/60),a=t%60;return a>0?`${o} h ${a} min ago`:`${o} h ago`}function yi(r,n){let e=r.lastAgentUpdateAt?Date.parse(r.lastAgentUpdateAt):NaN;return!Number.isFinite(e)||n-e<md?null:vo(r.lastAgentUpdateAt,n)}function bo(r){if(r.status==="error")return!1;let n=r.live?.status;return n!==void 0?n==="working"||n==="background":r.status==="running"}function ct(r){return bo(r.spec)}function $r(...r){return r.filter(n=>!!n).join(`
`)}function wo(r,n){return r.errorCause?{message:`Could not load data file "${n}".`,details:r.errorCause}:{message:r.errorMessage??"",details:""}}function Ut(r,n){if(!r)return null;let e=r.activeDataFile??r.spec.dataFile??"",t=n(e)||"data file",o=!ct(r);if(r.spec.status==="error"){if(r.spec.message){let a=r.errorMessage?wo(r,t):null;return{kind:"error",message:r.spec.message,details:a?$r(a.message,a.details):"",canRetry:!!r.errorMessage&&o}}return r.errorMessage?{kind:"error",...wo(r,t),canRetry:o}:{kind:"error",message:"The curation run reported an error.",details:"",canRetry:!1}}if(r.errorMessage){let a=wo(r,t);return{kind:"error",message:a.message,details:$r(a.details,r.spec.message),canRetry:o}}return r.refreshError?{kind:"warn",message:`Couldn't refresh ${t}, retrying`,details:$r(r.refreshError,r.spec.message),canRetry:o}:r.spec.message?{kind:"warn",message:r.spec.message,details:"",canRetry:!1}:null}function vi(r,n){let e=Ut(r,n);return e?$r(e.message,e.details):""}import{css as gd}from"lit";var Fr=gd`
  .status-pill {
    --cdv-pill-disc: var(--agys-ink-soft);
    display: inline-flex;
    align-items: center;
    gap: 5px;
    height: 22px;
    padding: 0 9px 0 3px;
    border-radius: var(--cdv-radius-pill);
    font-size: 11px;
    font-weight: 600;
    line-height: 1;
    white-space: nowrap;
    background: var(--agys-control);
    color: var(--agys-ink-soft);
  }

  .status-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 16px;
    height: 16px;
    border-radius: 50%;
    flex-shrink: 0;
    background: var(--cdv-pill-disc);
    color: var(--agys-canvas);
  }

  .tone-green {
    --cdv-pill-disc: var(--agys-ok);
    background: var(--agys-ok-soft);
    color: var(--agys-ok-ink);
  }

  .tone-amber {
    --cdv-pill-disc: var(--agys-warn);
    background: var(--agys-warn-soft);
    color: var(--agys-warn-ink);
  }

  .tone-red {
    --cdv-pill-disc: var(--agys-bad);
    background: var(--agys-bad-soft);
    color: var(--agys-bad-ink);
  }

  .tone-blue {
    --cdv-pill-disc: var(--agys-accent);
    background: var(--agys-accent-soft);
    color: var(--agys-accent-ink);
  }

  .tone-blue .status-icon,
  .ring-spinner {
    box-sizing: border-box;
    width: 14px;
    height: 14px;
    margin-left: 1px;
    border-radius: 50%;
    background: transparent;
    border: 2px solid color-mix(in srgb, var(--agys-accent) 28%, transparent);
    border-top-color: var(--agys-accent);
    animation: status-pill-spin 0.75s linear infinite;
  }

  @keyframes status-pill-spin {
    to {
      transform: rotate(360deg);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .tone-blue .status-icon,
    .ring-spinner {
      animation: none;
    }
  }

  .tone-neutral {
    --cdv-pill-disc: var(--agys-ink-soft);
    background: var(--agys-control);
    color: var(--agys-ink-soft);
  }
`;var xd={ready:{label:"Ready",tone:"tone-green",icon:"check"},running:{label:"Running",tone:"tone-blue",icon:""},loading:{label:"Loading",tone:"tone-blue",icon:""},error:{label:"Error",tone:"tone-red",icon:"close"},idle:{label:"Idle",tone:"tone-neutral",icon:"remove"}},Ue=class extends vd{constructor(){super(...arguments);this.fileAccess=A}render(){let e=this.state?.data,t=e?.spec,o=e?.isLoading?"loading":e?.errorMessage?"error":t?.status??"idle",a=t?.status==="running"?gi(t.live):null,i=e?.resultStatus,{label:s,tone:l,icon:c}=xd[o],d=vi(e,u=>this.fileAccess.displayPath(u));return Lr`
      <div class="status-region" role="status">
        <span
          class="status-pill status-badge status-${o} ${l}"
          title=${d||Mr}>
          <span class="status-icon" aria-hidden="true">
            ${c?Lr`<agys-icon name=${c} size="xs"></agys-icon>`:Mr}
          </span>
          <span class="status-text">${s}</span>
        </span>
        ${i&&i!=="completed"?Lr`
              <span class="status-pill tone-amber data-status-pill">
                <span class="status-icon" aria-hidden="true">
                  <agys-icon name="priority_high" size="xs"></agys-icon>
                </span>
                <span>${i}</span>
              </span>
            `:Mr}
      </div>
      ${a?this.renderProgress(a):Mr}
    `}renderProgress(e){return Lr`
      <div
        class="progress-container"
        role="progressbar"
        aria-label=${e.label}
        aria-valuemin="0"
        aria-valuemax="100"
        aria-valuenow=${String(e.percent)}>
        <div class="progress-bar-wrap">
          <div
            class="progress-fill"
            style=${wd({width:`${e.percent}%`})}></div>
        </div>
        <span class="progress-pct">${e.percent}%</span>
        <span class="progress-label">${e.label}</span>
      </div>
    `}};Ue.styles=[Fr,yd`
      :host {
        display: flex;
        align-items: center;
        gap: var(--agys-space-2);
        margin-left: auto;
        color: var(--agys-ink);
        flex-shrink: 0;
        font-family: var(--agys-font);
      }

      .status-region {
        display: inline-flex;
        align-items: center;
        gap: var(--agys-space-2);
      }

      .progress-container {
        display: flex;
        align-items: center;
        gap: var(--agys-space-2);
        max-width: 280px;
      }

      .progress-bar-wrap {
        flex: 1;
        min-width: 72px;
        height: 6px;
        background: var(--agys-control);
        border-radius: var(--cdv-radius-pill);
        overflow: hidden;
      }

      .progress-fill {
        height: 100%;
        background: var(--agys-accent);
        border-radius: var(--cdv-radius-pill);
        transition: width 0.3s ease;
      }

      .progress-label {
        font-size: 11px;
        color: var(--agys-ink-soft);
        white-space: nowrap;
      }

      .progress-pct {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        min-width: 32px;
        text-align: right;
      }

      @media (prefers-reduced-motion: reduce) {
        .progress-fill {
          transition: none;
        }
      }
    `],p([bi({context:G,subscribe:!0}),wi()],Ue.prototype,"state",2),p([bi({context:_,subscribe:!0}),wi()],Ue.prototype,"fileAccess",2),Ue=p([bd("curated-dataset-header")],Ue);import{consume as Ri}from"@lit/context";import{Task as Cd}from"@lit/task";import{css as Td,html as te,LitElement as Ed,nothing as ut}from"lit";import{customElement as Pd,state as xo}from"lit/decorators.js";import{windowOpen as $d}from"safevalues/dom";import{customElement as Sd,property as H}from"lit/decorators";import{classMap as kd}from"lit/directives/class-map.js";function Ar(r,n){for(let e of r.getAttributeNames())(e==="title"||e.startsWith("aria-"))&&console.warn(`<${r.localName}> ignores ${e}; ${n}`)}var F=class extends L{constructor(){super();this.variant="secondary";this.disabled=!1;this.leadingIcon="";this.trailingIcon="";this.label="";this.tooltip="";this.iconOnly=!1;this.controls=[];this.describedBy=[];this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Ar(this,"use label, tooltip, pressed, expanded, haspopup, controls or describedBy.")}updated(e){(e.has("iconOnly")||e.has("label"))&&this.iconOnly&&!this.label&&console.warn("<agys-button icon-only> needs a label.",this);let t=this.renderRoot.querySelector("button");t&&(e.has("controls")&&"ariaControlsElements"in t&&(t.ariaControlsElements=xi(this.controls)),e.has("describedBy")&&"ariaDescribedByElements"in t&&(t.ariaDescribedByElements=xi(this.describedBy)))}get buttonClasses(){return kd({"has-leading-icon":!!this.leadingIcon,"has-trailing-icon":!!this.trailingIcon,"icon-only":this.iconOnly})}render(){return E`<button
      type="button"
      class=${this.buttonClasses}
      ?disabled=${this.disabled}
      aria-label=${this.label||D}
      title=${this.tooltip||D}
      aria-pressed=${Si(this.pressed)}
      aria-expanded=${Si(this.expanded)}
      aria-haspopup=${this.haspopup??D}
    >${this.renderIcon(this.leadingIcon)}${this.iconOnly?D:E`<slot></slot>${this.renderIcon(this.trailingIcon)}`}</button>`}renderIcon(e){return e?E`<agys-icon name=${e}></agys-icon>`:D}};F.shadowRootOptions={...L.shadowRootOptions,delegatesFocus:!0},F.styles=I`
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
  `,p([H({type:String,reflect:!0})],F.prototype,"variant",2),p([H({type:String,reflect:!0})],F.prototype,"size",2),p([H({type:Boolean,reflect:!0})],F.prototype,"disabled",2),p([H({type:String,attribute:"leading-icon"})],F.prototype,"leadingIcon",2),p([H({type:String,attribute:"trailing-icon"})],F.prototype,"trailingIcon",2),p([H({type:String})],F.prototype,"label",2),p([H({type:String})],F.prototype,"tooltip",2),p([H({type:Boolean,reflect:!0,attribute:"icon-only"})],F.prototype,"iconOnly",2),p([H({type:Boolean,reflect:!0})],F.prototype,"pressed",2),p([H({type:Boolean})],F.prototype,"expanded",2),p([H({type:String})],F.prototype,"haspopup",2),p([H({attribute:!1})],F.prototype,"controls",2),p([H({attribute:!1})],F.prototype,"describedBy",2),F=p([Sd("agys-button")],F);function xi(r){return r.length?[...r]:null}function Si(r){return r===void 0?D:r?"true":"false"}function w(r,n,e){r.dispatchEvent(new CustomEvent(n,{detail:e,bubbles:!0,composed:!0}))}import{css as Rd}from"lit";var dt=Rd`
  .icon-button {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    box-sizing: border-box;
    width: 24px;
    height: 24px;
    padding: 0;
    border: none;
    border-radius: var(--agys-radius-sm);
    background: transparent;
    color: var(--agys-ink-soft);
    font: inherit;
    text-decoration: none;
    cursor: pointer;
    transition:
      background-color 0.12s ease,
      color 0.12s ease;
  }

  .icon-button:hover:not(:disabled) {
    background: var(--agys-hover);
    color: var(--agys-ink);
  }

  .icon-button:disabled {
    color: var(--agys-ink-faint);
    cursor: default;
  }

  .link-button {
    padding: 0;
    border: none;
    border-radius: var(--agys-radius-sm);
    background: none;
    font: inherit;
    color: var(--agys-accent-ink);
    cursor: pointer;
  }

  .link-button:hover:not(:disabled) {
    text-decoration: underline;
  }

  .icon-button:focus-visible,
  .link-button:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: 2px;
  }
`;import{css as ki}from"lit";var Ir=ki`
  :host {
    display: block;
    height: 100%;
    box-sizing: border-box;
    overflow: auto;
    padding: var(--agys-space-2) var(--agys-space-3) var(--agys-space-4);
    font-family: var(--agys-font);
    color: var(--agys-ink);
    background: var(--agys-canvas);
  }

  .empty {
    text-align: center;
    color: var(--agys-ink-soft);
    font-size: 13px;
    padding: 40px;
  }
`,Dr=ki`
  .card {
    background: var(--agys-paper);
    border-radius: var(--agys-radius-lg);
    padding: var(--agys-space-3);
    box-shadow:
      0 0 0 1px var(--agys-card-edge),
      var(--agys-lift-1);
    transition: box-shadow 0.15s ease;
  }

  .card:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: 2px;
  }

  .list-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    max-width: var(--cdv-read-max);
    margin: var(--agys-space-2) auto var(--agys-space-3);
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--agys-ink-soft);
  }

  .list-count {
    font-family: var(--agys-font-mono);
    font-size: 11px;
    font-weight: 500;
    padding: 2px var(--agys-space-2);
    border-radius: var(--cdv-radius-pill);
    background: var(--agys-control);
    color: var(--agys-ink-soft);
    font-variant-numeric: tabular-nums;
  }
`;var Fd=[],Ld=4,Md=new Intl.NumberFormat("en-US");function Ad(r){return r.endsWith(".pdf.html")||!zn(r)&&/(?:^|\/)processed\/[^/]+$/.test(r)}function Id(r){return/\.(xml|html?)$/i.test(r.trim())}var Pe=class extends Ed{constructor(){super(...arguments);this.fileAccess=A;this.expandedPaperIds=new Set;this.expandedRevision=0;this.folderFilesTask=new Cd(this,{args:()=>[this.resolvePapers().papers,this.fileAccess],task:async([e,t],{signal:o})=>{if(e.length===0)return new Map;let a=await Promise.all(e.map(async i=>{let s=i.sourceFiles[0]??i.pdfFiles[0],l=await t.listPaperFiles({...s?{filepath:s}:{},paperId:i.id}).catch(()=>({files:[]}));return[i.id,l]}));return o.aborted?new Map:new Map(a)}})}willUpdate(){let e=this.state?.data.spec.revision??0;(e!==this.expandedRevision||this.resolvePapers().papers.length===0)&&(this.expandedRevision=e,this.expandedPaperIds.size>0&&(this.expandedPaperIds=new Set))}resolvePapers(){let e=this.state?.data,t=e?.papers&&e.papers.length>0?e.papers:Fd,o=e?.unmatchedPaperRecords??0;return{papers:t,unmatched:o}}mergedFilesForPaper(e){let t=new Set,o=[],a=[],i=(d,u)=>{let h=this.fileAccess.displayPath(d).toLowerCase();!h||t.has(h)||Ad(h)||(t.add(h),(zn(h)?a:o).push({file:d,isPdf:u}))};for(let d of e.sourceFiles)i(d,de(d));for(let d of e.pdfFiles)i(d,!0);let s=this.folderFilesTask.value?.get(e.id)?.files??[];for(let d of s)i(d.path,d.kind==="pdf"||de(d.path));let l=[...o,...a],c=Math.min(o.length>0?o.length:l.length,Ld);return{files:l,collapsedLimit:c}}openFile(e,t){let o=Ne(Ea(t),e.id)??{quote:"",pdfFile:null,textFile:t,label:e.id};w(this,"source-view",o)}onCardClick(e,t){!t.url||e.target?.closest("button, agys-button, a")||this.renderRoot.ownerDocument.getSelection()?.toString()||$d(window,t.url,"_blank","noopener")}render(){let e=this.state?.data,{papers:t,unmatched:o}=this.resolvePapers(),a=(e?.rows.length??0)>0||e?.spec.status==="ready";return t.length===0?te`<div class="empty">No papers loaded.</div>`:te`
      <div class="list-header">
        <span>Source Papers</span>
        <span class="list-count">${t.length}</span>
      </div>
      <div class="paper-list">
        ${t.map(i=>this.renderPaper(i,a))}
      </div>
      ${o>0?te`
            <div class="unmatched-note">
              ${o}
              ${o===1?"record matches":"records match"} no
              listed paper.
            </div>
          `:ut}
    `}renderPaper(e,t){let o=e.recordCount>0?`${e.recordCount} ${e.recordCount===1?"record":"records"}`:t?"0 records":null,{files:a,collapsedLimit:i}=this.mergedFilesForPaper(e),s=this.expandedPaperIds.has(e.id),l=s?a:a.slice(0,i),c=a.length-i,d=this.folderFilesTask.value?.get(e.id),u=d?.downloadSource?`Source: ${d.downloadSource}`:null;return te`
      <div
        class="card paper-item"
        ?data-clickable=${!!e.url}
        @click=${h=>{this.onCardClick(h,e)}}
      >
        <div class="paper-main">
          <div class="paper-top">
            <span class="paper-badge">${e.badge}</span>
            <span class="paper-id">${e.id}</span>
            ${o?te`
                  <span
                    class="record-count ${e.recordCount===0?"zero":""}"
                    >${o}</span
                  >
                `:ut}
            ${u?te`
                  <span class="meta-chip" title=${u}
                    ><span class="meta-chip-text">${u}</span></span
                  >
                `:ut}
          </div>
          ${d?.title?te`<div class="paper-title">${d.title}</div>`:ut}
          ${a.length>0?te`
                <div class="source-files">
                  ${l.map(({file:h,isPdf:m})=>this.renderFileChip(e,h,m))}
                </div>
              `:ut}
          ${c>0?this.renderFilesToggle(e.id,s,c):ut}
        </div>
        ${e.url?te`<a
              class="icon-button link-icon"
              href=${e.url}
              target="_blank"
              rel="noopener"
              aria-label="Open ${e.id} in a new tab"
              title="Open ${e.id} in a new tab"
              ><agys-icon name="open_in_new"></agys-icon></a
            >`:""}
      </div>
    `}renderFilesToggle(e,t,o){let a=t?"See less":`See ${Md.format(o)} more`;return te`
      <agys-button
        class="files-toggle"
        variant="ghost"
        leading-icon=${t?"expand_less":"expand_more"}
        .expanded=${t}
        label="${a} for ${e}"
        @click=${i=>{this.toggleFiles(e,i.currentTarget)}}
      >
        <span>${a}</span>
      </agys-button>
    `}async toggleFiles(e,t){let o=new Set(this.expandedPaperIds),a=o.delete(e);if(a||o.add(e),this.expandedPaperIds=o,!a)return;await this.updateComplete;let i=t.closest(".paper-item");i&&this.revealCard(i)}revealCard(e){let t=Number(getComputedStyle(this).paddingTop.replace(/px$/,""))||0,o=this.getBoundingClientRect().top+t-e.getBoundingClientRect().top;o>0&&(this.scrollTop-=o)}renderFileChip(e,t,o){let a=o||de(t)?"picture_as_pdf":st(t)?"table_chart":Id(t)?"code":"description",i=this.fileAccess.displayPath(t);return te`
      <button
        type="button"
        class="source-file-chip"
        title="View ${i}"
        @click=${()=>{this.openFile(e,t)}}
      >
        <agys-icon name=${a} size="sm"></agys-icon>
        <span class="source-file-label">${i}</span>
      </button>
    `}};Pe.styles=[dt,Ir,Dr,Td`
      .paper-list {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-2);
        max-width: var(--cdv-read-max);
        margin: 0 auto;
      }

      .paper-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: var(--agys-space-3);
        transition: background-color 0.12s ease;
      }

      .paper-item[data-clickable] {
        cursor: pointer;
      }

      .paper-item[data-clickable]:hover {
        background: var(--agys-hover);
      }

      .paper-main {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-2);
        flex: 1;
        min-width: 0;
      }

      .paper-top {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: var(--agys-space-2);
      }

      .paper-badge {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 500;
        color: var(--agys-ink-soft);
        flex-shrink: 0;
      }

      .paper-id {
        font-size: 13.5px;
        font-weight: 600;
        color: var(--agys-ink);
        min-width: 120px;
        margin-right: auto;
        word-break: break-all;
      }

      .paper-title {
        font-size: 13px;
        color: var(--agys-ink);
      }

      .record-count,
      .meta-chip {
        display: inline-flex;
        align-items: center;
        height: 20px;
        padding: 0 var(--agys-space-2);
        border-radius: var(--cdv-radius-pill);
        background: var(--agys-control);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 500;
        font-variant-numeric: tabular-nums;
        flex-shrink: 0;
      }

      .record-count.zero {
        background: var(--agys-warn-soft);
        color: var(--agys-warn-ink);
      }

      .meta-chip {
        max-width: 220px;
      }

      .meta-chip-text {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .source-files {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        width: 100%;
      }

      .source-file-chip {
        display: inline-flex;
        align-items: center;
        gap: 4px;
        box-sizing: border-box;
        height: 24px;
        max-width: 100%;
        font-size: 11px;
        padding: 0 10px;
        border: none;
        border-radius: var(--cdv-radius-pill);
        background: var(--agys-raised);
        box-shadow:
          0 0 0 1px var(--agys-card-edge),
          var(--agys-lift-1);
        color: var(--agys-ink);
        font-family: var(--agys-font-mono);
        cursor: pointer;
        transition:
          background-color 0.12s ease,
          color 0.12s ease;
      }

      .source-file-chip:hover {
        background: var(--agys-hover);
        color: var(--agys-accent-ink);
      }

      .source-file-chip:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: 2px;
      }

      .source-file-chip agys-icon {
        color: var(--agys-ink-soft);
        flex-shrink: 0;
      }

      .source-file-chip:hover agys-icon {
        color: inherit;
      }

      .source-file-label {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .files-toggle {
        align-self: flex-start;
      }

      .link-icon {
        flex-shrink: 0;
        align-self: center;
        color: var(--agys-ink-soft);
      }

      .unmatched-note {
        max-width: var(--cdv-read-max);
        margin: 14px auto 0;
        font-size: 12px;
        color: var(--agys-ink-soft);
      }
    `],p([Ri({context:G,subscribe:!0}),xo()],Pe.prototype,"state",2),p([Ri({context:_,subscribe:!0}),xo()],Pe.prototype,"fileAccess",2),p([xo()],Pe.prototype,"expandedPaperIds",2),Pe=p([Pd("curated-dataset-papers-tab")],Pe);import{consume as Fi}from"@lit/context";import{css as Nd,html as B,LitElement as Od,nothing as Fe}from"lit";import{customElement as Vd,state as Li}from"lit/decorators.js";import{styleMap as zd}from"lit/directives/style-map.js";var $e=class{constructor(n,e){this.host=n;this.breakpointPx=e;this.isWide=!1;this.observer=null;this.frameId=null;this.host.addController(this)}hostConnected(){this.setWide(this.host.getBoundingClientRect().width>this.breakpointPx),!(typeof ResizeObserver>"u")&&(this.observer=new ResizeObserver(n=>{let e=n[0];if(!e)return;let t=e.contentBoxSize?.[0]?.inlineSize??e.contentRect.width;this.frameId!==null&&cancelAnimationFrame(this.frameId),this.frameId=requestAnimationFrame(()=>{this.frameId=null,this.observer&&this.setWide(t>this.breakpointPx)})}),this.observer.observe(this.host))}hostDisconnected(){this.frameId!==null&&(cancelAnimationFrame(this.frameId),this.frameId=null),this.observer?.disconnect(),this.observer=null}setWide(n){this.isWide!==n&&(this.isWide=n,this.host.requestUpdate())}};function We(r){let n=null;return(...e)=>{if(n!==null&&n.args.length===e.length&&n.args.every((o,a)=>o===e[a]))return n.result;let t=r(...e);return n={args:e,result:t},t}}function Dd(r){if(r.fieldSources.size>0)return!0;let n=typeof r.record.verbatim_source_text=="string";return r.sources.some(e=>!e.isFigure&&e.rects.length>0||Object.keys(e.tableLocator?.cellCoordinates??{}).length>0||e.quote!==""&&(n||!e.isFigure&&!e.pdfFile&&(hr(e.sourceFile)||mr(e.sourceFile)!==null)))}var Ci=We(r=>{let n=!1;for(let e of r)if(!(e.fieldSources.size===0&&!e.sources.some(t=>!t.isFigure))&&(n=!0,Dd(e)))return!1;return n}),Ti=We((r,n,e)=>{if(r.length===0)return null;let t=new Set(e),o=n.leaves.filter(c=>!t.has(c.id)).map(c=>({id:c.id,steps:c.id.split(".")})),a=0,i=0;for(let c of r)for(let d of o)T(R(c.record,d.steps))!==""&&(i++,ke(c,d.id)!==void 0&&a++);if(i===0)return null;let s=Math.round(a/i*100),l=a===0?0:a===i?100:Math.min(99,Math.max(1,s));return{sourced:a,total:i,percent:l}});import{css as _d}from"lit";var pt=_d`
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
`;import{html as $i,nothing as Ei}from"lit";function _r(r,n,e){let t=r?.kind==="error"?r:null,o=r?.kind==="warn"?r:null;return $i`
    <agys-alert
      class=${n}
      .message=${t?.message??""}
      .details=${t?.details??""}
    >
      ${t?.canRetry?Pi(e):Ei}
    </agys-alert>
    <agys-alert
      class="run-warning"
      tone="warning"
      .message=${o?.message??""}
      .details=${o?.details??""}
    >
      ${o?.canRetry?Pi(e):Ei}
    </agys-alert>
  `}function Pi(r){return $i`
    <agys-button slot="action" class="retry-btn" @click=${r}>
      Retry
    </agys-button>
  `}var Hd={complete:B`<agys-icon name="check" size="sm"></agys-icon>`,running:"",error:"!",skipped:"\u2013",pending:""},Bd={working:"tone-blue",waiting:"tone-amber",idle:"tone-neutral",background:"tone-neutral",stalled:"tone-red",done:"tone-green",error:"tone-red"},Mi={working:"",waiting:"priority_high",idle:"more_horiz",background:"more_horiz",stalled:"priority_high",done:"check",error:"close"},Ud="The agent's turn ended. Commands it started in the background may still be running.",Wd=30*1e3,qe=class extends Od{constructor(){super(...arguments);this.fileAccess=A;this.viewport=new $e(this,440);this.clockTimer=null}connectedCallback(){super.connectedCallback(),this.clockTimer=setInterval(()=>{this.state?.data.spec.live&&this.requestUpdate()},Wd)}disconnectedCallback(){super.disconnectedCallback(),this.clockTimer!==null&&clearInterval(this.clockTimer),this.clockTimer=null}render(){let e=this.state?.data,t=this.state?.view,o=e?.spec.live,a=Ut(e,u=>this.fileAccess.displayPath(u)),i=o?hi(o,e?.errorMessage??null,e?.spec.status):null,s=o?.status==="waiting"||o?.status==="stalled"||o?.status==="error"||e?.spec.status==="error",l=e&&!e.isLoading&&!e.errorMessage?Ti(e.rows,e.columns,t?.hiddenColumns):null,c=e?.activeDataFile??e?.spec.dataFile??null,d=(e?.dataFiles?.length??0)>1&&c?this.fileAccess.displayPath(c):null;return B`
      ${_r(a,"pipeline-error",()=>{w(this,"retry-load",null)})}
      ${!o||!i?B`<div class="empty">No run progress yet.</div>`:B`
            <div class="list-header">
              <span>Status</span>
            </div>
            ${this.renderLiveMeta(o,i)}
            <div class="pipeline" ?data-narrow=${!this.viewport.isWide}>
              ${fi(o,{loadError:e?.errorMessage??null,runStatus:e?.spec.status,cellCoverage:l,coverageFileLabel:d}).map(u=>this.renderStage(u,s))}
            </div>
          `}
    `}renderLiveMeta(e,t){let o=Date.now(),a=vo(e.startedAt,o),i=yi(e,o);return B`
      <div class="live-meta">
        <span class="status-pill chip ${Bd[t]}" data-status=${t}>
          <span class="status-icon" aria-hidden="true"
            >${Mi[t]?B`<agys-icon
                  name=${Mi[t]}
                  size="xs"
                ></agys-icon>`:Fe}</span
          ><span class="status-text">${pi[t]}</span>
        </span>
        ${a?B`<span class="live-started">Started ${a}</span>`:Fe}
        ${i?B`<span class="live-agent">Agent last updated ${i}</span>`:Fe}
        ${t==="idle"?B`<span class="live-note">${Ud}</span>`:Fe}
      </div>
    `}renderStage(e,t){let o=e.status==="running"&&!t;return B`
      <div
        class="card stage-box"
        data-status=${e.status}
        ?data-running=${o}
      >
        ${e.status==="pending"||e.status==="running"&&!o?Fe:B`
              <span
                class="stage-icon ${o?"ring-spinner":""}"
                data-status=${e.status}
                aria-hidden="true"
                >${Hd[e.status]}</span
              >
            `}
        <div class="stage-info">
          <div class="stage-name">${e.title}</div>
          <span class="sr-only"
            >${e.status==="running"&&t?"paused":e.status}</span
          >
          <div class="stage-label">${e.label}</div>
          ${e.countText!==null&&e.percent!==null?B`
                <div
                  class="stage-count"
                  title=${e.countTitle||Fe}
                >${e.countText}</div>
                ${e.countTitle?B`<span class="sr-only">${e.countTitle}</span>`:Fe}
                <div class="stage-bar">
                  <div
                    class="stage-bar-fill"
                    style=${zd({width:`${e.percent}%`})}
                  ></div>
                </div>
              `:Fe}
        </div>
      </div>
    `}};qe.styles=[Ir,Dr,Fr,pt,Nd`
      agys-alert:not([empty]) {
        max-width: var(--cdv-read-max);
        margin: 0 auto var(--agys-space-4);
      }

      .pipeline {
        display: flex;
        flex-direction: row;
        align-items: stretch;
        justify-content: center;
        gap: 20px;
        max-width: var(--cdv-read-max);
        margin: 0 auto calc(2 * var(--agys-space-3));
      }

      .stage-box {
        position: relative;
        flex: 1 1 0;
        min-width: 0;
        display: flex;
        align-items: center;
        gap: var(--agys-space-2);
      }

      .stage-box + .stage-box::before {
        content: '';
        position: absolute;
        left: -20px;
        top: 50%;
        width: 20px;
        height: 2px;
        background: var(--agys-rule);
        transform: translateY(-50%);
        pointer-events: none;
      }

      .pipeline[data-narrow] {
        flex-direction: column;
        gap: var(--agys-space-4);
      }

      .pipeline[data-narrow] .stage-box + .stage-box::before {
        left: 50%;
        top: calc(-1 * var(--agys-space-4));
        width: 2px;
        height: var(--agys-space-4);
        transform: translateX(-50%);
      }

      .stage-box[data-running] {
        box-shadow: inset 0 0 0 1.5px var(--agys-accent);
        animation: stage-pulse 2s ease-in-out infinite;
      }

      @keyframes stage-pulse {
        0%,
        100% {
          box-shadow: inset 0 0 0 1.5px var(--agys-accent);
        }
        50% {
          box-shadow:
            inset 0 0 0 1.5px var(--agys-accent),
            0 0 0 3px var(--agys-accent-soft);
        }
      }

      @media (prefers-reduced-motion: reduce) {
        .stage-box[data-running] {
          animation: none;
        }
      }

      .stage-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        font-size: 12px;
        font-weight: 700;
        flex-shrink: 0;
        background: var(--agys-control);
        color: var(--agys-ink-soft);
      }

      .stage-icon[data-status='complete'] {
        background: var(--agys-ok-soft);
        color: var(--agys-ok-ink);
      }

      .stage-icon[data-status='running'] {
        width: 18px;
        height: 18px;
        margin-left: 0;
      }

      .stage-icon[data-status='error'] {
        background: var(--agys-bad-soft);
        color: var(--agys-bad-ink);
      }

      .stage-info {
        flex: 1;
        min-width: 0;
      }

      .stage-name {
        font-size: 13px;
        font-weight: 600;
        color: var(--agys-ink);
      }

      .stage-label {
        font-size: 11px;
        color: var(--agys-ink-soft);
        margin-top: 2px;
      }

      .stage-count {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        margin-top: var(--agys-space-1);
        font-variant-numeric: tabular-nums;
      }

      .stage-bar {
        height: 4px;
        margin-top: var(--agys-space-1);
        border-radius: 2px;
        background: var(--agys-control);
        overflow: hidden;
      }

      .stage-bar-fill {
        height: 100%;
        background: var(--agys-accent);
      }

      .stage-box[data-status='complete'] .stage-bar-fill {
        background: var(--agys-ok);
      }

      /* The stage an errored run stopped at is the current one, but it no longer
         runs, so it gets the error ring. */
      .stage-box[data-status='error'] {
        box-shadow: inset 0 0 0 1.5px var(--agys-bad);
        animation: none;
      }

      .stage-box[data-status='error'] .stage-bar-fill {
        background: var(--agys-bad);
      }

      .live-meta {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: var(--agys-space-2) var(--agys-space-3);
        max-width: var(--cdv-read-max);
        margin: 0 auto var(--agys-space-4);
        font-size: 11px;
        color: var(--agys-ink-soft);
      }

      .live-note {
        flex-basis: 100%;
      }
    `],p([Fi({context:G,subscribe:!0}),Li()],qe.prototype,"state",2),p([Fi({context:_,subscribe:!0}),Li()],qe.prototype,"fileAccess",2),qe=p([Vd("curated-dataset-pipeline-tab")],qe);import{customElement as qd,property as Nr}from"lit/decorators";import{classMap as Gd}from"lit/directives/class-map.js";var K=class extends L{constructor(){super();this.value="";this.selected=!1;this.disabled=!1;this.tooltip="";this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Ar(this,"use tooltip, and put the label in its content.")}get control(){let e=this.parentElement;return e?.localName==="agys-segments"?e:null}willUpdate(){let e=this.control;e&&(this.selected=this.value===e.value)}get segmentClasses(){return Gd({segment:!0,selected:this.selected,disabled:this.disabled})}render(){return E`<button
      type="button"
      class=${this.segmentClasses}
      ?disabled=${this.disabled}
      aria-pressed=${this.selected?"true":"false"}
      title=${this.tooltip||D}
    ><slot></slot></button>`}};K.shadowRootOptions={...L.shadowRootOptions,delegatesFocus:!0},K.styles=I`
    :host {
      display: inline-flex;
      flex: none;
    }

    :host([hidden]) {
      display: none;
    }

    /* With the track's 2px padding, 28px (--agys-control-h) tall. The track's
       dense sets --_segment-padding. */
    .segment {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      box-sizing: border-box;
      height: calc(var(--agys-control-h) - 4px);
      margin: 0;
      padding: 0 var(--_segment-padding, 10px);
      border: none;
      border-radius: var(--agys-radius-sm);
      background: transparent;
      color: var(--agys-ink-soft);
      font: 500 12px/16px var(--agys-font);
      white-space: nowrap;
      user-select: none;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease,
        box-shadow 0.15s ease;
    }

    .segment:hover:not(.disabled) {
      color: var(--agys-ink);
    }

    .segment.selected {
      background: var(--agys-seg-selected);
      color: var(--agys-ink);
      box-shadow: var(--agys-lift-1);
    }

    .segment.disabled {
      color: var(--agys-ink-faint);
      cursor: not-allowed;
    }

    .segment:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }

    @media (prefers-reduced-motion: reduce) {
      .segment {
        transition: none;
      }
    }

    /* Forced colours drop the fill and the shadow. */
    @media (forced-colors: active) {
      .segment.selected {
        outline: 1px solid CanvasText;
        outline-offset: -1px;
      }
    }
  `,p([Nr({reflect:!0})],K.prototype,"value",2),p([Nr({type:Boolean,reflect:!0})],K.prototype,"selected",2),p([Nr({type:Boolean,reflect:!0})],K.prototype,"disabled",2),p([Nr({type:String})],K.prototype,"tooltip",2),K=p([qd("agys-segment")],K);import{customElement as Kd,property as So}from"lit/decorators";var Le=class extends L{constructor(){super();this.currentValue="";this.wrap=!1;this.dense=!1;this.refreshSegments=()=>{for(let e of this.segments)e.requestUpdate()};this.addEventListener("click",e=>{let t=e.target,o=t instanceof Element?t.closest("agys-segment"):null;if(!o||o.parentElement!==this)return;let a=this.value;if(o.value===a)return;this.value=o.value;let i=new Event("change",{bubbles:!0,cancelable:!0});this.dispatchEvent(i)||(this.value=a)})}get value(){return this.currentValue}set value(e){this.currentValue=e,this.refreshSegments()}connectedCallback(){super.connectedCallback(),this.setAttribute("role","group")}get segments(){return Array.from(this.children).filter(e=>e instanceof K)}render(){return E`<slot @slotchange=${this.refreshSegments}></slot>`}};Le.styles=I`
    :host {
      display: inline-flex;
      align-items: center;
      gap: var(--agys-space-1);
      width: fit-content;
      max-width: 100%;
      box-sizing: border-box;
      padding: 2px;
      background: var(--agys-control);
      border-radius: var(--agys-radius-md);
    }

    :host([hidden]) {
      display: none;
    }

    :host([wrap]) {
      flex-wrap: wrap;
    }

    /* Read by each <agys-segment>. */
    :host([dense]) {
      --_segment-padding: 6px;
    }
  `,p([So({reflect:!0})],Le.prototype,"value",1),p([So({type:Boolean,reflect:!0})],Le.prototype,"wrap",2),p([So({type:Boolean,reflect:!0})],Le.prototype,"dense",2),Le=p([Kd("agys-segments")],Le);import{css as Xd,html as Yd,LitElement as Qd}from"lit";import{customElement as Zd,property as eu}from"lit/decorators.js";import{css as jd,html as Jd}from"lit";var ht=jd`
  /* Right-to-left so a long path loses its start, not the file name. */
  .path-text {
    display: block;
    min-width: 0;
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
    direction: rtl;
    text-align: left;
  }
`;function mt(r){return Jd`<span class="path-text"><bdi dir="ltr">${r}</bdi></span>`}var ft=class extends Qd{constructor(){super(...arguments);this.label=""}render(){return Yd`
      <div class="toolbar">
        <span class="source-badge" title=${this.label}>${mt(this.label)}</span>
        <div class="controls">
          <slot name="controls"></slot>
          <slot name="actions"></slot>
        </div>
      </div>
      <div class="body"><slot></slot></div>
    `}};ft.styles=[ht,Xd`
      :host {
        display: flex;
        flex-direction: column;
        height: 100%;
        width: 100%;
        min-height: 0;
        background: var(--agys-canvas);
        overflow: hidden;
      }

      .toolbar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: var(--agys-space-2);
        min-height: calc(var(--agys-control-h) + 2 * var(--agys-space-1));
        padding: var(--agys-space-1) var(--agys-space-3);
        background: var(--agys-sunken);
        font-size: 12px;
        flex-shrink: 0;
        box-sizing: border-box;
      }

      .source-badge {
        flex: 0 1 auto;
        min-width: 0;
        max-width: 100%;
        overflow: hidden;
        padding: 2px var(--agys-space-2);
        border-radius: var(--cdv-radius-pill);
        background: var(--agys-paper);
        color: var(--agys-ink-soft);
        font-size: 11px;
        font-weight: 600;
      }

      .controls {
        display: flex;
        align-items: center;
        gap: 6px;
        flex-shrink: 0;
      }

      .body {
        position: relative;
        display: flex;
        flex-direction: column;
        flex: 1;
        min-height: 0;
        overflow: hidden;
      }
    `],p([eu({type:String})],ft.prototype,"label",2),ft=p([Zd("curated-dataset-source-frame")],ft);import{css as ku,html as To}from"lit";import{customElement as Ru,property as zr}from"lit/decorators.js";import{sanitizeHtmlAssertUnchanged as Yi}from"safevalues";import{setElementInnerHtml as Qi}from"safevalues/dom";import{sanitizeHtmlToFragment as tu}from"safevalues";var Ai=1e7,ru=3e7,nu=2048,Ii=new Map([["nbsp"," "],["amp","&"],["lt","<"],["gt",">"],["quot",'"'],["apos","'"],["semi",";"]]),ko=new Map,ou=new Set(["nbsp","amp","lt","gt","quot","apos"]),au=/&(?:#(\d+)|#x([0-9a-fA-F]+)|([A-Za-z][A-Za-z0-9]{1,31}));/g;function Di(r,n){let e=Number(n===16?`0x${r}`:r);return Number.isInteger(e)&&e>0&&e<=1114111&&(e<55296||e>57343)?String.fromCodePoint(e):""}function iu(r,n){let e=Ii.get(n);if(e!==void 0)return e;let t=n.toLowerCase();if(ou.has(t))return Ii.get(t)??r;if(typeof document>"u")return r;let o=ko.get(n);if(o!==void 0)return o;let a=tu(r).textContent??"",i=a&&!a.endsWith(";")?a:r;return ko.size<nu&&ko.set(n,i),i}function zi(r){return r.replace(au,(n,e,t,o)=>e!==void 0?Di(e,10):t!==void 0?Di(t,16):o!==void 0?iu(n,o):n)}var su=new Set(["italic","bold","roman","sans-serif","fixed-case","styled-content","overline","strike","sup","sub","sc","underline","monospace","xref","ext-link","uri","email","named-content","abbrev","chem-struct","inline-formula","surname","given-names","a","span","em","strong","i","b","code","u","s","del","ins","small","big","mark","abbr","dfn","cite","q","time","data","var","samp","kbd","bdi","bdo","ruby","rt","rp","tt","font","label","math","mi","mn","mo","mtext","ms","mrow","msup","msub","msubsup","mmultiscripts","mprescripts","none","mfrac","msqrt","mroot","mover","munder","munderover","mfenced","menclose","mstyle","mpadded","mphantom","mspace","mglyph","merror","semantics","annotation"]),Hi=new Set(["mi","mn","mo","mtext","ms","annotation"]);function re(r){let n=r.indexOf(":");return n>=0?r.slice(n+1):r}function lu(r){return su.has(re(r))}var cu=new Set(["area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"]),qt=new Set(["pre","preformat","code","textarea","tex-math"]),du=new Set(["address","article","aside","blockquote","details","div","dl","fieldset","figcaption","figure","footer","form","h1","h2","h3","h4","h5","h6","header","hgroup","hr","main","nav","ol","p","pre","section","table","ul"]),uu=new Map([["li",new Set(["li"])],["dt",new Set(["dt","dd"])],["dd",new Set(["dt","dd"])],["tr",new Set(["tr"])],["td",new Set(["td","th"])],["th",new Set(["td","th"])],["option",new Set(["option"])]]),_i=new Set(["article","aside","blockquote","div","dl","main","menu","nav","ol","optgroup","section","select","table","tbody","tfoot","thead","ul"]),pu=/<!--[\s\S]*?(?:-->|$)|<!\[CDATA\[[\s\S]*?(?:\]\]>|$)|<\?[\s\S]*?(?:\?>|$)|<!(?:[^>"'[]|"[^"]*(?:"|$)|'[^']*(?:'|$)|\[[\s\S]*?(?:\]|$))*>?|<\/?[A-Za-z][\w:.-]*(?:\s(?:[^<>"']|"[^"]*"|'[^']*')*|\s*\/)?>|[^<]+|</g,hu=/^<(\/?)([A-Za-z][\w:.-]*)([\s\S]*?)(\/?)>$/,mu=/(\s+)([^\s=/>]+)(?:(\s*=\s*)("[^"]*"|'[^']*'|[^\s"'>/]+))?|(\s+|[^\s]+)/g,fu=/<!--[\s\S]*?(?:-->|$)|<(script|style)\b(?:\s(?:[^<>"']|"[^"]*"|'[^']*')*?)?(?:\/>|>[\s\S]*?(?:<\/\1\s*>|$))/gi,Ni=new Set(["head","noscript","svg"]),gu=new Set(["base","basefont","bgsound","link","meta","noframes","noscript","script","style","template","title"]);function Me(r,n){let e=document.createElement("span");return n&&(e.className=n),e.dataset.ignorable="",e.textContent=r,e}function Or(r,n){let e=document.createElement("span");return e.className=n,e.textContent=r,e}function Wt(r,n){if(n.isEnd||!n.attrs){r.appendChild(Me(n.raw,"tok-tag"));return}let e=Me(""),t=n.isEnd?"</":"<";e.appendChild(Or(`${t}${n.rawName}`,"tok-tag"));for(let a of n.attrs.matchAll(mu))a[2]!==void 0?(e.appendChild(document.createTextNode(a[1])),e.appendChild(Or(a[2],"tok-attr")),a[3]!==void 0&&(e.appendChild(document.createTextNode(a[3])),e.appendChild(Or(a[4]??"","tok-val")))):a[5]!==void 0&&e.appendChild(document.createTextNode(a[5]));let o=n.raw.endsWith("/>")?"/>":">";e.appendChild(Or(o,"tok-tag")),r.appendChild(e)}function Bi(r,n){let e=[];for(let t of r.matchAll(pu)){let o=t[0];if(o.startsWith("<!--")||o.startsWith("<?")){e.push({kind:"comment",raw:o});continue}if(o.startsWith("<![CDATA[")){let s=o.endsWith("]]>"),l=o.slice(9,s?o.length-3:o.length);e.push({kind:"cdata",body:l,closed:s});continue}if(o.startsWith("<!")){e.push({kind:"comment",raw:o});continue}let a=hu.exec(o);if(a){let s=a[1]==="/",l=a[2],c=l.toLowerCase(),d=a[3],u=!s&&(a[4]==="/"||n==="html"&&cu.has(c));e.push({kind:"tag",raw:o,name:c,rawName:l,attrs:d,isEnd:s,selfClosing:u,isInline:lu(c)});continue}let i=e[e.length-1];i?.kind==="text"?e[e.length-1]={kind:"text",raw:i.raw+o}:e.push({kind:"text",raw:o})}return e}function Ui(r){return r.replace(fu,(n,e)=>e?"":n)}function Wi(r){let n=[],e=[];for(let t of r){if(e.length>0){if(!(e[0]==="head"&&e.length===1&&(t.kind==="tag"?t.name!=="head"&&!gu.has(t.name)&&(!t.isEnd||t.name==="body"||t.name==="html"):t.kind==="text"&&t.raw.trim()!==""))){if(t.kind==="tag"){if(!t.isEnd&&!t.selfClosing&&(Ni.has(t.name)||e[0]==="head"))e.push(t.name);else if(t.isEnd){let i=e.lastIndexOf(t.name);i>=0&&(e.length=i)}}continue}e.length=0}if(t.kind==="tag"&&Ni.has(t.name)){!t.isEnd&&!t.selfClosing&&e.push(t.name);continue}let o=n[n.length-1];t.kind==="text"&&o?.kind==="text"?n[n.length-1]={kind:"text",raw:o.raw+t.raw}:n.push(t)}return n}function Oi(r){return r?r.kind==="cdata"?!0:r.kind==="tag"?r.isInline:r.kind==="text"?r.raw.trim()!=="":!1:!1}function qi(r,n){let e=r[n];return e?.kind!=="comment"||!e.raw.startsWith("<!--")&&!e.raw.startsWith("<?")||e.raw.includes(`
`)?!1:Oi(r[n-1])||Oi(r[n+1])}function Vi(r,n){let e=r[n];return e?e.kind==="comment"?!qi(r,n):e.kind==="tag"?!e.isInline:!1:!0}function Gi(r,n){if(r.length>(n==="html"?ru:Ai))return null;let e=n==="html"?Ui(r):r;if(e.length>Ai)return null;let t=Bi(e,n),o=n==="html"?Wi(t):t,a=document.createElement("pre");a.className="markup";let i=[],s=0,l=0,c=0,d=!0,u=!1,h=!1,m=!1,g=b=>{for(;i.length>b;){let y=i.pop();y&&(y.inline||c--,qt.has(re(y.name))&&s--,re(y.name)==="math"&&l--)}},f=b=>{u&&a.appendChild(document.createTextNode(`
`)),b>0&&a.appendChild(Me("  ".repeat(b))),d=!1,u=!0,h=!1,m=!1};for(let b=0;b<o.length;b++){let y=o[b];if(y.kind==="comment"){qi(o,b)?(d&&u&&f(c),a.appendChild(Me(y.raw,"tok-comment")),u=!0,d=!1):(f(c),a.appendChild(Me(y.raw,"tok-comment")),d=!0,h=!1,m=!1);continue}if(y.kind==="cdata"){d&&u&&f(c),a.appendChild(Me("<![CDATA[","tok-comment")),y.body&&(a.appendChild(document.createTextNode(y.body)),h=!0,m=y.body.endsWith(" ")),y.closed&&a.appendChild(Me("]]>","tok-comment")),u=!0,d=!1;continue}if(y.kind==="text"){let x=zi(y.raw);if(s===0){if(l>0&&x.trim()===""&&!Hi.has(re(i[i.length-1]?.name??"")))continue;x=x.replace(/\s+/g," "),(d||Vi(o,b-1))&&(x=x.trimStart()),Vi(o,b+1)&&(x=x.trimEnd())}if(x==="")continue;d&&u&&f(c),s===0&&x.startsWith(" ")&&(m||!h)&&(a.appendChild(Me(" ")),x=x.slice(1)),x!==""&&(a.appendChild(document.createTextNode(x)),h=!0,m=x.endsWith(" ")),u=!0,d=!1;continue}if(y.isInline){if(d&&u&&f(c),Wt(a,y),u=!0,h=!0,d=!1,!y.isEnd&&!y.selfClosing)i.push({name:y.name,inline:!0,hadBlockChild:!1}),qt.has(re(y.name))&&s++,re(y.name)==="math"&&l++;else if(y.isEnd){for(let x=i.length-1;x>=0;x--)if(i[x].name===y.name){g(x);break}}continue}if(y.isEnd){let x=-1;for(let N=i.length-1;N>=0;N--)if(i[N].name===y.name){x=N;break}if(x>=0){let N=i[x];g(x),(N.hadBlockChild||d)&&f(c),Wt(a,y),d=!0}else f(c),Wt(a,y),d=!0;h=!1,m=!1}else{n==="html"&&Ki(i,y.name,g);let x=i[i.length-1];if(x&&(x.hadBlockChild=!0),y.name==="br"){d&&u&&f(c),Wt(a,y),u=!0,d=!0,h=!1,m=!1;continue}f(c),Wt(a,y),y.selfClosing?d=!0:(i.push({name:y.name,inline:!1,hadBlockChild:!1}),c++,qt.has(re(y.name))&&s++,d=!1),h=!1,m=!1}}return a}function Ki(r,n,e){if(du.has(n))for(let o=r.length-1;o>=0;o--){let a=r[o].name;if(a==="p"){e(o);break}if(_i.has(a)||a==="td"||a==="th"||a==="li"||a==="dd")break}let t=uu.get(n);if(t)for(let o=r.length-1;o>=0;o--){let a=r[o].name;if(t.has(a)){e(o);break}if(_i.has(a)||(n==="td"||n==="th")&&a==="tr")break}}function ji(r,n){let e=n==="html"?Ui(r):r,t=Bi(e,n),o=n==="html"?Wi(t):t,a=[],i=0,s=0,l=u=>{for(;a.length>u;){let h=a.pop();h&&(qt.has(re(h.name))&&i--,re(h.name)==="math"&&s--)}},c=[],d=u=>{if(!u)return;let h=c[c.length-1]??"";i===0&&h.endsWith(" ")&&u.startsWith(" ")&&(u=u.slice(1)),u&&c.push(u)};for(let u of o)if(u.kind==="text"){let h=zi(u.raw);if(i>0){c.push(h);continue}if(s>0&&h.trim()===""&&!Hi.has(re(a[a.length-1]?.name??"")))continue;d(h.replace(/\s+/g," "))}else if(u.kind==="cdata")d(i>0?u.body:u.body.replace(/\s+/g," "));else if(u.kind==="tag"){let h=re(u.name);if(u.isInline||(!u.isEnd&&n==="html"&&Ki(a,u.name,l),c.push(h==="td"||h==="th"?" ":`
`)),!u.isEnd&&!u.selfClosing)a.push({name:u.name,inline:u.isInline,hadBlockChild:!1}),qt.has(h)&&i++,h==="math"&&s++;else if(u.isEnd){for(let m=a.length-1;m>=0;m--)if(a[m].name===u.name){l(m);break}}}return c.join("").replace(/[ \t]+\n/g,`
`).replace(/\n[ \t]+/g,`
`).replace(/\n{3,}/g,`

`).trim()}function yu(r){return r.normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[\u00AD\u200B-\u200D\uFEFF]/g,"").toLowerCase().replace(/[\p{P}\p{S}]/gu,"")}function Vr(r,n){let e=Math.max(16,r.length);for(;e<n;)e*=2;let t=new Int32Array(e);return t.set(r),t}function Ro(r){let n=[],e="",t=new Int32Array(r.length),o=new Int32Array(r.length),a=0;for(let i=0;i<r.length;){let s=r.charCodeAt(i);if(s>=48&&s<=57||s>=97&&s<=122||s>=65&&s<=90){let u=s>=65&&s<=90?String.fromCharCode(s+32):r[i];e+=u,e.length>=4096&&(n.push(e),e=""),a>=t.length&&(t=Vr(t,a+1),o=Vr(o,a+1)),t[a]=i,o[a]=i+1,a++,i++;continue}if(s>=9&&s<=13||s>=32&&s<=126){i++;continue}let l=r.codePointAt(i),c=String.fromCodePoint(l),d=yu(c).replace(/\s/gu,"");if(d.length>0){a+d.length>t.length&&(t=Vr(t,a+d.length),o=Vr(o,a+d.length));for(let u=0;u<d.length;u++)e+=d[u],t[a]=i,o[a]=i+c.length,a++;e.length>=4096&&(n.push(e),e="")}i+=c.length}return e&&n.push(e),{text:n.join(""),starts:t.subarray(0,a),ends:o.subarray(0,a)}}var vu=15;function Ji(r,n,e){let t=r.indexOf(n);if(t!==-1)return{range:{start:t,end:t+n.length},method:"exact"};let o=Ro(n),a=o.text.length;if(a===0)return null;let i=(e&&(e.value??=Ro(r)))??Ro(r),s=i.text.indexOf(o.text);if(s===-1)return null;let l=n.slice(0,o.starts[0]),c=n.slice(o.ends[a-1]);return{range:{start:wu(r,i.starts[s],l),end:bu(r,i.ends[s+a-1],c)},method:"normalized"}}function gt(r,n,e={}){let t=n.trim();if(!r||!t)return null;let o=Ji(r,t,e);if(o!==null)return o;if(/\.{3,}|\u2026/u.test(t)){let a=t.split(/\s*(?:\.{3,}|\u2026)\s*/u).map(i=>i.trim()).filter(i=>i.length>=vu).sort((i,s)=>s.length-i.length);for(let i of a){let s=Ji(r,i,e);if(s!==null)return s}}return null}function bu(r,n,e){let t=e.replace(/\s/gu,""),o=n,a=n;for(let i of t){for(;o<r.length&&/\s/u.test(r[o]);)o++;if(!r.startsWith(i,o))break;o+=i.length,a=o}return a}function wu(r,n,e){let t=[...e.replace(/\s/gu,"")].reverse(),o=n,a=n;for(let i of t){for(;o>0&&/\s/u.test(r[o-1]);)o--;if(o<i.length||r.slice(o-i.length,o)!==i)break;o-=i.length,a=o}return a}function Xi(r,n){if(!r||!Number.isInteger(n)||n<1)return null;let t=new RegExp(`---\\s*PAGE\\s+${n}(?:\\s+START)?\\s*---`,"i").exec(r);if(!t||t.index===void 0)return null;let o=t.index,a=o+t[0].length,i=r.slice(a),l=new RegExp(`---\\s*PAGE\\s+${n}\\s+END\\s*---`,"i").exec(i);if(l&&l.index!==void 0)return{start:o,end:a+l.index};let d=/---\s*PAGE\s+\d+(?:\s+START)?\s*---/i.exec(i);return d&&d.index!==void 0?{start:o,end:a+d.index}:{start:o,end:r.length}}import{css as xu}from"lit";var yt=xu`
  :host {
    display: flex;
    flex-direction: column;
    height: 100%;
    width: 100%;
    min-height: 0;
    background-color: var(--agys-sunken);
    overflow: hidden;
  }

  .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 8px;
    height: 100%;
    width: 100%;
    color: var(--agys-ink-soft);
    font-size: 13px;
    text-align: center;
    padding: 24px;
    box-sizing: border-box;
  }
`;import{LitElement as Su}from"lit";import{property as Co}from"lit/decorators.js";var ne=class extends Su{constructor(){super(...arguments);this.quote="";this.sourceLabel="";this.searchTriggerId=0}reportNoMatch(){w(this,"search-no-matches",null)}};p([Co({type:String})],ne.prototype,"quote",2),p([Co({type:String})],ne.prototype,"sourceLabel",2),p([Co({type:Number})],ne.prototype,"searchTriggerId",2);var we=class extends ne{constructor(){super();this.content="";this.plainText=!1;this.markupKind="";this.pageNumber=null;this.md=null;this.foldedCacheKey="";this.foldedTextCache={};this.sourceLabel="Source Text"}connectedCallback(){super.connectedCallback(),window.markdownit&&(this.md=window.markdownit({html:!1,linkify:!0,typographer:!0}))}disconnectedCallback(){super.disconnectedCallback(),this.foldedCacheKey="",this.foldedTextCache={}}updated(e){e.has("content")||e.has("plainText")||e.has("markupKind")?(this.foldedCacheKey="",this.foldedTextCache={},this.renderMarkdownContent(),(this.quote||this.pageNumber)&&this.applyQuoteHighlight()):(e.has("quote")||e.has("pageNumber")||e.has("searchTriggerId"))&&this.applyQuoteHighlight()}effectiveMarkupKind(){if(this.markupKind==="xml"||this.markupKind==="html")return this.markupKind;if(this.plainText){if(/^\s*<(?:!doctype\s+html|html\b)/i.test(this.content))return"html";if(/^\s*<(?:\?xml\b|!doctype\s+article\b|article\b)/i.test(this.content))return"xml"}return""}renderMarkdownContent(){let e=this.renderRoot.querySelector("#markdown-body");if(!e)return;if(!this.content){e.textContent="";return}let t=this.effectiveMarkupKind();if(t){let o=Gi(this.content,t);if(o){e.classList.remove("plain"),e.replaceChildren(o);return}e.classList.add("plain"),e.textContent=ji(this.content,t);return}if(e.classList.toggle("plain",this.plainText),this.plainText)e.textContent=this.content;else if(this.md)Qi(e,Yi(this.md.render(this.content)));else{let o=this.content.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");Qi(e,Yi(o.replace(/\n/g,"<br>")))}}clearExistingMarks(e){let t=e.querySelectorAll("mark.evidence-highlight");for(let o of Array.from(t)){let a=o.parentNode;if(!a)continue;let i=o.previousSibling,s=o.nextSibling,l=o.firstChild,c=o.lastChild;for(;o.firstChild;)a.insertBefore(o.firstChild,o);a.removeChild(o);for(let d of[i,l,c,s])d instanceof Text&&d.parentNode===a&&this.mergeTextRun(d)}}mergeTextRun(e){let t=e;for(;t.previousSibling instanceof Text;)t=t.previousSibling;for(;t.nextSibling instanceof Text;){let o=t.nextSibling;t.data+=o.data,o.remove()}t.data.length===0&&t.remove()}applyQuoteHighlight(){let e=this.renderRoot.querySelector("#markdown-body");if(!e)return!1;this.clearExistingMarks(e);let t=!!this.quote?.trim(),o=typeof this.pageNumber=="number"&&this.pageNumber>=1;if(!t&&!o)return!1;let a=document.createTreeWalker(e,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT,{acceptNode:m=>m instanceof Element?m.hasAttribute("data-ignorable")?NodeFilter.FILTER_REJECT:NodeFilter.FILTER_SKIP:NodeFilter.FILTER_ACCEPT}),i=[],s=[],l=0;for(let m=a.nextNode();m;m=a.nextNode()){if(!(m instanceof Text))continue;let g=m.nodeValue??"",f=l+g.length;s.push(g),i.push({node:m,start:l,end:f}),l=f}let c=s.join(""),d=o?Xi(c,this.pageNumber):null;if(!t){if(d){let g=new RegExp(`---\\s*PAGE\\s+${this.pageNumber}(?:\\s+START)?\\s*---`,"i").exec(c.slice(d.start)),f=g?d.start+g[0].length:Math.min(c.length,d.start+20);return this.wrapRangeInMark(i,{start:d.start,end:f}),this.scrollToHighlight(),!0}return!1}let u=null;if(d){let m=gt(c.slice(d.start,d.end),this.quote);m&&(u={start:d.start+m.range.start,end:d.start+m.range.end})}return u||(this.foldedCacheKey!==c&&(this.foldedCacheKey=c,this.foldedTextCache={}),u=gt(c,this.quote,this.foldedTextCache)?.range??null),u?this.wrapRangeInMark(i,u)?(this.scrollToHighlight(),!0):!1:(this.reportNoMatch(),!1)}wrapRangeInMark(e,t){let o=null;for(let a=e.length-1;a>=0;a--){let i=e[a];if(i.end<=t.start||i.start>=t.end)continue;let s=i.node.nodeValue||"",l=Math.max(0,t.start-i.start),c=Math.min(s.length,t.end-i.start);if(l>=c)continue;let d=s.slice(l,c);if(!d.trim()&&/[\r\n]/.test(d))continue;let h=!!i.node.parentElement?.closest("pre, .plain")?Cu(s,l,c):[{start:l,end:c}];for(let m=h.length-1;m>=0;m--){let g=h[m],f=i.node,b=f.splitText(g.end),y=f.splitText(g.start),x=document.createElement("mark");x.className="evidence-highlight",f.parentNode?.insertBefore(x,b),x.appendChild(y),o=x}}return o}scrollToHighlight(){let e=this.renderRoot.querySelector("mark.evidence-highlight");e&&(e.scrollIntoView({behavior:"smooth",block:"center"}),requestAnimationFrame(()=>{e.isConnected&&e.scrollIntoView({behavior:"smooth",block:"center"})}))}render(){return To`
      <curated-dataset-source-frame .label=${this.sourceLabel}>
        <slot name="actions" slot="actions"></slot>
        ${this.content?To`
              <div
                class="viewer-scroll"
                tabindex="0"
                role="region"
                aria-label=${this.sourceLabel}
              >
                <div class="markdown-body" id="markdown-body"></div>
              </div>
            `:To`<div class="empty-state">No manuscript loaded.</div>`}
      </curated-dataset-source-frame>
    `}};we.styles=[yt,ku`
      .viewer-scroll {
        flex: 1;
        overflow: auto;
        padding: var(--agys-space-4);
        display: flex;
        justify-content: center;
        align-items: flex-start;
        position: relative;
        background: var(--agys-canvas);
      }

      .viewer-scroll:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: -2px;
      }

      .markdown-body {
        color: var(--agys-ink);
        max-width: var(--cdv-read-max);
        width: 100%;
        box-sizing: border-box;
        line-height: 1.6;
        font-size: 13.5px;
        overflow-wrap: break-word;
      }

      .markdown-body.plain {
        white-space: pre-wrap;
        font-family: var(--agys-font-mono);
        font-size: 12px;
      }

      .markdown-body pre.markup {
        margin: 0;
        padding: 0;
        background: none;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
        overflow-x: visible;
        font-family: var(--agys-font-mono);
        font-size: 12px;
        line-height: 1.55;
        color: var(--agys-ink);
      }

      .markdown-body .tok-tag {
        color: var(--cdv-tok-tag);
      }

      .markdown-body .tok-attr {
        color: var(--cdv-tok-attr);
      }

      .markdown-body .tok-val {
        color: var(--cdv-tok-val);
      }

      .markdown-body .tok-comment {
        color: var(--cdv-tok-comment);
        font-style: italic;
      }

      .markdown-body h1,
      .markdown-body h2,
      .markdown-body h3,
      .markdown-body h4 {
        margin-top: 1.3em;
        margin-bottom: 0.5em;
        font-weight: 600;
        line-height: 1.3;
      }

      .markdown-body h1 {
        font-size: 18px;
        border-bottom: 1px solid var(--agys-rule);
        padding-bottom: 6px;
      }

      .markdown-body h2 {
        font-size: 15px;
      }

      .markdown-body h3 {
        font-size: 13.5px;
      }

      .markdown-body p {
        margin: 0.75em 0;
      }

      .markdown-body blockquote {
        margin: 0.75em 0;
        padding: var(--agys-space-2) var(--agys-space-3);
        background: var(--agys-sunken);
        border-radius: var(--agys-radius-sm);
        color: var(--agys-ink-soft);
      }

      .markdown-body pre {
        background: var(--agys-sunken);
        padding: var(--agys-space-3);
        border-radius: var(--agys-radius-sm);
        overflow-x: auto;
        font-family: var(--agys-font-mono);
        font-size: 12px;
      }

      .markdown-body code {
        background: var(--agys-sunken);
        padding: 1px 4px;
        border-radius: var(--agys-radius-sm);
        font-family: var(--agys-font-mono);
        font-size: 12.5px;
      }

      .markdown-body table {
        border-collapse: collapse;
        width: 100%;
        margin: var(--agys-space-3) 0;
        font-size: 13px;
      }

      .markdown-body th,
      .markdown-body td {
        border: 1px solid var(--agys-rule);
        padding: 6px 10px;
        text-align: left;
      }

      .markdown-body th {
        background: var(--agys-sunken);
        font-weight: 600;
      }

      mark.evidence-highlight {
        border-radius: 2px;
        padding: 1px 2px;
        color: inherit;
        background: color-mix(in srgb, var(--agys-accent) 25%, transparent);
        border-bottom: 2px solid var(--agys-accent);
      }
    `],p([zr({type:String})],we.prototype,"content",2),p([zr({type:Boolean})],we.prototype,"plainText",2),p([zr({type:String})],we.prototype,"markupKind",2),p([zr({type:Number})],we.prototype,"pageNumber",2),we=p([Ru("curated-dataset-markdown-pane")],we);function Cu(r,n,e){let t=r.slice(n,e),o=[],a=0;for(let i of t.matchAll(/[^\S\r\n]*(?:\r\n|\r|\n)\s*/g)){let s=i.index??0;s>a&&o.push({start:n+a,end:n+s}),a=s+i[0].length}return a<t.length&&o.push({start:n+a,end:e}),o}import{initialState as Fo,Task as Au,TaskStatus as Iu}from"@lit/task";import{css as Du,html as bt,nothing as Hr}from"lit";import{customElement as _u,property as Br,state as cs}from"lit/decorators.js";import{trustedResourceUrl as Nu}from"safevalues";import{createWorker as Ou}from"safevalues/dom";function vt(r,n){let e,t=(...o)=>{clearTimeout(e),e=setTimeout(()=>{e=void 0,r(...o)},n)};return t.cancel=()=>{clearTimeout(e),e=void 0},t}var Zi=6,es=4,Tu="color-mix(in srgb, var(--agys-accent) 25%, transparent)";function Eu(r){let n=[];for(let e=0;e<r.length;e++){let t=r[e];for(let o=0;o<t.length;o++)/\s/.test(t[o])||n.push(e)}return n}function Eo(r,n,e){let t=new Set;for(let o=n;o<e&&o<r.length;o++)t.add(r[o]);return t}function Pu(r,n,e){let t=gt(r,n);return t?Eo(e,t.range.start,t.range.end):null}function $u(r,n,e){let t=r.strippedConcat.length,o=gt(r.strippedConcat+n.strippedConcat,e);if(!o)return null;let{start:a,end:i}=o.range;if(a>=t||i<=t)return null;let s=Eo(r.charToSpanMap,a,t),l=Eo(n.charToSpanMap,0,i-t);return s.size===0||l.size===0?null:{firstPageSpans:s,secondPageSpans:l}}function Ge(r){if(!r)return;let n=r.querySelectorAll(".evidence-box");for(let t of Array.from(n))t.remove();let e=r.querySelectorAll("span");for(let t of Array.from(e)){let o=t;o.style.backgroundColor="",o.style.borderRadius="",o.classList.remove("highlight")}}function ts(r,n){if(!r||(Ge(r),!n||n.size===0))return null;let e=Array.from(r.querySelectorAll("span")),t=1/0,o=1/0,a=-1/0,i=-1/0,s=!1,l=r.getBoundingClientRect();for(let d of n){if(d<0||d>=e.length)continue;let u=e[d];u.classList.add("highlight"),u.style.backgroundColor=Tu,u.style.borderRadius="2px";let h=u.getBoundingClientRect();if(h.width>0&&h.height>0){let m=h.left-l.left,g=h.top-l.top;t=Math.min(t,m),o=Math.min(o,g),a=Math.max(a,m+h.width),i=Math.max(i,g+h.height),s=!0}}if(!s)return null;let c=document.createElement("div");return c.className="evidence-box",c.style.position="absolute",c.style.left=`${Math.max(0,t-Zi)}px`,c.style.top=`${Math.max(0,o-es)}px`,c.style.width=`${a-t+Zi*2}px`,c.style.height=`${i-o+es*2}px`,c.style.pointerEvents="none",c.style.zIndex="5",r.appendChild(c),c}var Gt=class{constructor(){this.pages=new Map}indexPage(n,e){let t=e.map(o=>o.str);this.pages.set(n,{pageNumber:n,items:e,strippedConcat:t.join("").replace(/\s/g,""),charToSpanMap:Eu(t)})}clear(){this.pages.clear()}search(n){if(!n||!n.trim())return null;let e=n.replace(/\s/g,""),t=Array.from(this.pages.values()).sort((o,a)=>o.pageNumber-a.pageNumber);for(let o of t){let a=Pu(o.strippedConcat,e,o.charToSpanMap);if(a&&a.size>0)return{initialPage:o.pageNumber,pageMatches:new Map([[o.pageNumber,a]])}}for(let o=0;o<t.length-1;o++){let a=t[o],i=t[o+1];if(i.pageNumber!==a.pageNumber+1)continue;let s=$u(a,i,e);if(s)return{initialPage:a.pageNumber,pageMatches:new Map([[a.pageNumber,s.firstPageSpans],[i.pageNumber,s.secondPageSpans]])}}return null}};function Fu(r,n){return{left:r.x*n.width,top:r.y*n.height,width:r.width*n.width,height:r.height*n.height}}function rs(r,n,e,t){Ge(r);let o=null;for(let a of n){let i=Fu(a,e),s=document.createElement("div");s.className=t?"evidence-box figure":"evidence-box",s.style.position="absolute",s.style.left=`${i.left}px`,s.style.top=`${i.top}px`,s.style.width=`${i.width}px`,s.style.height=`${i.height}px`,s.style.pointerEvents="none",s.style.zIndex="5",r.appendChild(s),o||(o=s)}return o}function ns(r,n){let{x:e,y:t,width:o,height:a}=r;switch(n){case 90:return{x:1-t-a,y:e,width:a,height:o};case 180:return{x:1-e-o,y:1-t-a,width:o,height:a};case 270:return{x:t,y:1-e-o,width:a,height:o};default:return r}}function os(r){let n=Math.hypot(r[2],r[3]),e=Math.atan2(r[1],r[0]);return{left:r[4]+n*Math.sin(e),top:r[5]-n*Math.cos(e),fontHeight:n,angle:e}}function Kt(r,n){if(typeof r!="number"||!Number.isFinite(r)||n<=0)return null;let e=Math.trunc(r);return e>=1&&e<=n?e:null}function as(r){let{hasBoxes:n,targetPage:e,isInitialLoad:t}=r,o=r.quote.trim();return n&&e!==null?{kind:"boxes",page:e}:o&&e!==null?{kind:"scoped",page:e,quote:r.quote,showFirst:t}:o?{kind:"search",quote:r.quote,showFirst:t}:e!==null?{kind:"page",page:e}:{kind:"clear",firstLoad:t}}function Po(r,n){return!(r>0)||!(n>0)?1.3:Math.max(.5,Math.min(1.3,n/r))}var Lu=.5,Mu=4,is=25;function ss(r,n){let e=Math.max(-is,Math.min(is,n));return Math.max(Lu,Math.min(Mu,r*Math.exp(-e/100)))}var Ke=new Map;function ls(r,n){let e=Ke.get(r);if(e&&e.numPages===n)return Ke.delete(r),Ke.set(r,e),e;if(Ke.size>=4){let o=Ke.keys().next().value;o!==void 0&&Ke.delete(o)}let t={url:r,numPages:n,pages:new Map};return Ke.set(r,t),t}function $o(r,n){r.pages.set(n.pageNumber,n)}var ds=16,Vu=150,zu=16777216,Hu=8,Bu={width:612,height:792};function jt(){let r=window.devicePixelRatio;return Number.isFinite(r)&&r>0?r:1}function Uu(r,n){if(!Number.isFinite(r.width)||!Number.isFinite(r.height)||r.width<=0||r.height<=0)return{width:1,height:1,transform:void 0};let e=r.width*r.height,t=Math.min(n,Math.sqrt(zu/e)),o=Math.max(1,Math.floor(r.width*t)),a=Math.max(1,Math.floor(r.height*t)),i=o/r.width,s=a/r.height;return{width:o,height:a,transform:i===1&&s===1?void 0:[i,0,0,s,0,0]}}function us(r){return r.map((n,e)=>({str:n.str||"",spanIndex:e}))}function Lo(r,n){return r.turn===n.turn&&Math.abs(r.dpr-n.dpr)<.001&&Math.abs(r.scale-n.scale)<=.01}function Mo(r){let n=r.getAttribute("data-page");if(!n)return null;let e=Number(n);return Number.isInteger(e)&&e>=1?e:null}var oe=class extends ne{constructor(){super();this.pdfUrl="";this.pageNumber=null;this.highlightRects=[];this.isFigure=!1;this.currentPage=1;this.indexing=!1;this.pdf=null;this.pageBaseSizes=new Map;this.mountedPages=new Map;this.intersectingPages=new Set;this.pageObserver=null;this.observedScrollEl=null;this.observedWrappers=new WeakSet;this.scrollRafId=0;this.revealRafId=0;this.programmaticScroll=null;this.pendingScrollPage=null;this.worker=null;this.workerPages=new Set;this.allPagesRead=null;this.searchCounter=0;this.pendingQuote=null;this.currentPageMatches=new Map;this.zoom=1;this.turn=0;this.lastRoom=0;this.pendingEvidenceScroll=!1;this.resolutionQuery=null;this.onResolution=()=>{this.watchResolution(),this.pdf&&this.redrawLayout()};this.refitSoon=vt(()=>{this.refit()},Vu);this.resizeObserver=new ResizeObserver(()=>{this.refitSoon()});this.onWheel={handleEvent:e=>{if(!e.ctrlKey){this.programmaticScroll=null;return}e.preventDefault(),this.zoom=ss(this.zoom,e.deltaY),this.pdf&&this.redrawLayout()},passive:!1};this.onScroll={handleEvent:()=>{this.scrollRafId===0&&(this.scrollRafId=requestAnimationFrame(()=>{this.scrollRafId=0,this.updateCurrentPageFromScroll()}))},passive:!0};this.loadTask=new Au(this,{task:async([e],{signal:t})=>{if(!e)return Fo;let o=window.pdfjsLib;if(!o)throw new Error("PDF.js library is not loaded.");let a=await o.getDocument(e).promise;if(t.aborted)return a.destroy?.(),Fo;let i=Bu;if(a.numPages>=1){let s=await a.getPage(1);if(t.aborted)return a.destroy?.(),Fo;let l=s.getViewport({scale:1,rotation:s.rotate});i={width:l.width,height:l.height}}return{doc:a,cached:ls(e,a.numPages),firstPageSize:i}},args:()=>[this.pdfUrl],onComplete:e=>{this.pdf&&this.pdf!==e&&this.pdf.doc.destroy?.(),this.unmountAllPages(),this.pageBaseSizes.clear(),e.doc.numPages>=1&&this.pageBaseSizes.set(1,e.firstPageSize),this.pdf=e,this.currentPage=Kt(this.pageNumber,e.doc.numPages)??1,this.locate(e,!0)}});this.sourceLabel="Source PDF"}destroyPdf(){this.pdf&&(this.pdf.doc.destroy?.(),this.pdf=null)}connectedCallback(){super.connectedCallback(),this.resizeObserver.observe(this),this.watchResolution(),this.initWorker(),this.syncPageObserver(),this.pdfUrl&&!this.pdf&&this.loadTask.run()}disconnectedCallback(){super.disconnectedCallback(),this.loadTask.abort(),this.resizeObserver.disconnect(),this.refitSoon.cancel(),this.unwatchResolution(),this.scrollRafId!==0&&(cancelAnimationFrame(this.scrollRafId),this.scrollRafId=0),this.revealRafId!==0&&(cancelAnimationFrame(this.revealRafId),this.revealRafId=0),this.resetDocumentState(),this.stopWorker()}watchResolution(){this.unwatchResolution(),!(!this.isConnected||typeof window.matchMedia!="function")&&(this.resolutionQuery=window.matchMedia(`(resolution: ${jt()}dppx)`),this.resolutionQuery.addEventListener("change",this.onResolution))}unwatchResolution(){this.resolutionQuery?.removeEventListener("change",this.onResolution),this.resolutionQuery=null}initWorker(){if(!this.worker)try{this.worker=Ou(Nu`/worker.js`),this.worker.onmessage=e=>{this.handleSearchResult(e.data)},this.worker.onerror=()=>{this.stopWorker();let e=this.pdf;this.indexing&&this.pendingQuote&&e?this.searchOnMainThread(e,this.pendingQuote,this.searchCounter):this.indexing=!1}}catch{this.worker=null}}stopWorker(){this.worker?.terminate(),this.worker=null,this.workerPages.clear()}resetDocumentState(){this.destroyPdf(),this.disconnectPageObserver(),this.unmountAllPages(),this.pageBaseSizes.clear(),this.lastRoom=0,this.programmaticScroll=null,this.pendingScrollPage=null,this.pendingEvidenceScroll=!1,this.allPagesRead=null,this.currentPageMatches.clear(),this.pendingQuote=null,this.searchCounter++,this.indexing=!1}willUpdate(e){e.has("pdfUrl")&&(this.resetDocumentState(),this.zoom=1,this.turn=0,this.workerPages.clear(),this.worker?.postMessage({type:"CLEAR"}),this.currentPage=1)}scrollBox(){return this.renderRoot.querySelector(".viewer-scroll")}hasVisibleScrollBox(){return(this.scrollBox()?.clientHeight??0)>0}pageWrapper(e){return this.renderRoot.querySelector(`.page-wrapper[data-page="${e}"]`)}pageRoom(){let e=this.scrollBox();return e?e.clientWidth-2*ds:0}effectiveRoom(){let e=this.pageRoom();return e>0?e:this.lastRoom}turnedBaseSize(e){return this.turn%180!==0?{width:e.height,height:e.width}:e}pageScale(e,t){return Po(this.turnedBaseSize(e).width,t)*this.zoom}placeholderDimensions(e,t,o){let a=this.pageBaseSizes.get(t)??e.firstPageSize,{width:i,height:s}=this.turnedBaseSize(a),l=Po(i,o)*this.zoom;return{width:i*l,height:s*l}}expectedDrawParams(e,t){let o=this.pageBaseSizes.get(t)??e.firstPageSize;return{scale:this.pageScale(o,this.effectiveRoom()),turn:this.turn,dpr:jt()}}viewCentre(){let e=this.scrollBox();if(!e||e.clientWidth<=0||e.clientHeight<=0)return null;let t=e.scrollLeft+e.clientWidth/2,o=e.scrollTop+e.clientHeight/2,a=this.renderRoot.querySelectorAll(".page-wrapper"),i=null,s=1/0;for(let c of a){let d=c.offsetTop,u=d+c.offsetHeight,h=o<d?d-o:o>u?o-u:0;if(h<s&&(s=h,i=c,h===0))break}if(!i||i.offsetWidth<=0||i.offsetHeight<=0)return null;let l=Mo(i);return l===null?null:{pageNum:l,xFrac:Math.max(0,Math.min(1,(t-i.offsetLeft)/i.offsetWidth)),yFrac:Math.max(0,Math.min(1,(o-i.offsetTop)/i.offsetHeight))}}setViewCentre(e){let t=this.scrollBox(),o=this.pageWrapper(e.pageNum);!t||!o||(t.scrollLeft=Math.max(0,o.offsetLeft+e.xFrac*o.offsetWidth-t.clientWidth/2),t.scrollTop=Math.max(0,o.offsetTop+e.yFrac*o.offsetHeight-t.clientHeight/2))}refit(){let e=this.pdf,t=this.pageRoom();!e||t<=0||(this.needsRedrawForRoom(e,t,jt())?this.redrawLayout():(this.lastRoom=t,this.flushPendingScroll(e)))}needsRedrawForRoom(e,t,o){for(let i of this.mountedPages.values()){let s=this.pageBaseSizes.get(i.pageNum)??e.firstPageSize,l={scale:this.pageScale(s,t),turn:this.turn,dpr:o},c=i.drawn??(i.drawPromise?i.target:null);if(c&&!Lo(c,l))return!0}let a=this.lastRoom;if(a<=0)return!0;for(let i of[e.firstPageSize,...this.pageBaseSizes.values()]){let s=this.pageScale(i,t),l=this.pageScale(i,a);if(Math.abs(s-l)>.01)return!0}return!1}redrawLayout(){let e=this.pdf;if(!e)return;this.refitSoon.cancel();let t=this.viewCentre(),o=this.lastRoom<=0,a=this.pageRoom();a>0&&(this.lastRoom=a);let i=this.effectiveRoom();for(let s=1;s<=e.doc.numPages;s++){let l=this.pageWrapper(s);if(!l)continue;let{width:c,height:d}=this.placeholderDimensions(e,s,i);l.style.width=`${c}px`,l.style.height=`${d}px`}if((o||this.pendingScrollPage!==null)&&a>0)this.scrollToPage(this.pendingScrollPage??this.currentPage);else if(t&&(this.setViewCentre(t),this.programmaticScroll!==null)){let s=this.scrollBox();if(s){let l=s.scrollTop;this.programmaticScroll={from:l,to:l,kind:this.programmaticScroll.kind}}}this.requestUpdate();for(let s of this.mountedPages.values())this.startDraw(e,s);this.syncMountedWithViewport()}updated(e){if(this.syncPageObserver(),this.pdf){let t=this.pageRoom();if(this.lastRoom<=0&&t>0){let o=this.pageWrapper(1),a=this.placeholderDimensions(this.pdf,1,t).width;o!==null&&o.style.width.endsWith("px")&&Math.abs(Number(o.style.width.slice(0,-2))-a)<.5&&this.mountedPages.size===0&&this.pendingScrollPage===null?this.lastRoom=t:this.redrawLayout()}else this.lastRoom<=0?this.scheduleRevealCheck():(this.pendingScrollPage!==null||this.pendingEvidenceScroll)&&this.hasVisibleScrollBox()&&this.flushPendingScroll(this.pdf)}this.pdf&&!e.has("pdfUrl")&&(e.has("quote")||e.has("pageNumber")||e.has("highlightRects")||e.has("isFigure")||e.has("searchTriggerId"))&&this.locate(this.pdf,!1)}scrollToPage(e){let t=this.scrollBox(),o=this.pageWrapper(e);if(!t||!o||t.clientHeight<=0){this.pendingScrollPage=e,this.scheduleRevealCheck();return}this.pendingScrollPage=null;let a=Math.max(0,t.scrollHeight-t.clientHeight),i=Math.min(a,Math.max(0,o.offsetTop-ds));this.programmaticScroll={from:i,to:i,kind:"page"},t.scrollTop=i}scrollEvidenceIntoView(e){let t=this.scrollBox();if(!e||!t)return;let o=t.scrollTop,a=t.getBoundingClientRect(),i=e.getBoundingClientRect(),s=o+(i.top-a.top)+i.height/2,l=Math.max(0,t.scrollHeight-t.clientHeight),c=Math.min(l,Math.max(0,s-t.clientHeight/2));this.programmaticScroll={from:o,to:c,kind:"evidence"},e.scrollIntoView({behavior:"smooth",block:"center"})}scheduleRevealCheck(){this.revealRafId!==0||!this.isConnected||(this.revealRafId=requestAnimationFrame(()=>{this.revealRafId=0,this.flushRevealLayout()}))}flushRevealLayout(){let e=this.pdf;if(!e)return;let t=this.pageRoom();if(t>0&&this.needsRedrawForRoom(e,t,jt())){this.redrawLayout();return}t>0&&(this.lastRoom=t),this.flushPendingScroll(e)}flushPendingScroll(e){if(this.hasVisibleScrollBox()&&!(this.pendingScrollPage===null&&!this.pendingEvidenceScroll)){if(this.pendingScrollPage!==null&&this.scrollToPage(this.pendingScrollPage),this.pendingEvidenceScroll){let t=this.activeEvidencePage(e),o=this.highlightRects.length>0?t!==null?[t]:[]:[...this.currentPageMatches.keys()].sort((i,s)=>i-s),a=new Set(o);for(let i of o){let s=this.mountedPages.get(i);s?.viewport?this.applyHighlightsOnPage(e,s,i===t&&this.pendingEvidenceScroll):this.ensureDrawn(e,i,a)}}this.syncMountedWithViewport()}}isPageVisible(e){let t=this.scrollBox(),o=this.pageWrapper(e);if(!t||!o||t.clientHeight<=0)return!1;let a=t.scrollTop,i=a+t.clientHeight,s=o.offsetTop;return s+o.offsetHeight>a&&s<i}updateCurrentPageFromScroll(){let e=this.scrollBox();if(!e||!this.pdf||e.clientHeight<=0)return;let t=this.programmaticScroll;if(t!==null){let c=Math.min(t.from,t.to)-4,d=Math.max(t.from,t.to)+4;if(e.scrollTop>=c&&e.scrollTop<=d){t.from=t.to>=t.from?Math.min(t.to,Math.max(t.from,e.scrollTop)):Math.max(t.to,Math.min(t.from,e.scrollTop)),this.syncMountedWithViewport();return}this.programmaticScroll=null}let o=e.scrollTop,a=o+e.clientHeight,i=this.renderRoot.querySelectorAll(".page-wrapper"),s=this.currentPage,l=-1;for(let c of i){let d=Mo(c);if(d===null)continue;let u=c.offsetTop,h=u+c.offsetHeight,m=Math.min(a,h)-Math.max(o,u);m>l&&(l=m,s=d)}l>0&&s!==this.currentPage&&(this.currentPage=s,this.syncMountedWithViewport())}disconnectPageObserver(){this.pageObserver?.disconnect(),this.pageObserver=null,this.observedScrollEl=null,this.observedWrappers=new WeakSet,this.intersectingPages.clear()}syncPageObserver(){let e=this.scrollBox();if(e!==this.observedScrollEl&&(this.disconnectPageObserver(),this.observedScrollEl=e,e&&typeof IntersectionObserver=="function"&&(this.pageObserver=new IntersectionObserver(o=>{this.handleIntersections(o)},{root:e,rootMargin:"100% 0px"}))),!this.pageObserver)return;let t=this.renderRoot.querySelectorAll(".page-wrapper");for(let o of t)this.observedWrappers.has(o)||(this.observedWrappers.add(o),this.pageObserver.observe(o))}handleIntersections(e){for(let t of e){let o=Mo(t.target);o!==null&&(t.isIntersecting?this.intersectingPages.add(o):this.intersectingPages.delete(o))}if(this.pdf&&(this.lastRoom<=0&&this.pageRoom()>0||(this.pendingScrollPage!==null||this.pendingEvidenceScroll)&&this.hasVisibleScrollBox())){this.flushRevealLayout();return}this.syncMountedWithViewport()}pageDistanceToViewport(e,t){if(!t||t.clientHeight<=0)return Math.abs(e-this.currentPage)*1e3;let o=this.pageWrapper(e);if(!o)return 1/0;let a=t.scrollTop,i=a+t.clientHeight,s=o.offsetTop,l=s+o.offsetHeight;return l>a&&s<i?0:l<=a?a-l:s-i}maxMounted(e){let t=0;for(let o of this.intersectingPages)this.pageDistanceToViewport(o,e)===0&&t++;return Math.max(Hu,t)}syncMountedWithViewport(){let e=this.pdf;if(!e)return;let t=this.scrollBox(),o=[...this.intersectingPages].map(l=>({pageNum:l,dist:this.pageDistanceToViewport(l,t)})).sort((l,c)=>l.dist-c.dist||Math.abs(l.pageNum-this.currentPage)-Math.abs(c.pageNum-this.currentPage)||l.pageNum-c.pageNum),a=this.maxMounted(t),i=o.slice(0,a).map(l=>l.pageNum),s=new Set(i);for(let l of i)this.ensureDrawn(e,l,s);this.evictPagesTo(a,s)}evictPagesTo(e,t){if(this.mountedPages.size<=e)return;let o=this.scrollBox(),a=(s,l)=>{let c=this.intersectingPages.has(s)?1:0,d=this.intersectingPages.has(l)?1:0;return c!==d?c-d:this.pageDistanceToViewport(l,o)-this.pageDistanceToViewport(s,o)||Math.abs(l-this.currentPage)-Math.abs(s-this.currentPage)||l-s},i=[...this.mountedPages.keys()].filter(s=>!t?.has(s)).sort(a);for(let s of i){if(this.mountedPages.size<=e)return;this.evictPage(s)}for(let s of[...this.mountedPages.keys()].sort(a)){if(this.mountedPages.size<=e)return;this.evictPage(s)}}evictPage(e){let t=this.mountedPages.get(e);t&&(t.drawGeneration++,t.drawPromise=null,t.renderTask&&(t.renderTask.cancel(),t.renderTask=null),t.canvas.width=0,t.canvas.height=0,Ge(t.textLayer),t.textLayer.textContent="",t.canvas.remove(),t.textLayer.remove(),this.mountedPages.delete(e))}unmountAllPages(){for(let e of[...this.mountedPages.keys()])this.evictPage(e)}ensureMounted(e,t){let o=this.mountedPages.get(e);if(o)return o;let a=this.pageWrapper(e);if(!a)return null;let i=new Set(t);i.add(e),this.evictPagesTo(this.maxMounted(this.scrollBox())-1,i);let s=document.createElement("canvas"),l=document.createElement("div");l.className="textLayer",a.appendChild(s),a.appendChild(l);let c={pageNum:e,wrapper:a,canvas:s,textLayer:l,viewport:null,drawn:null,target:null,renderTask:null,drawGeneration:0,drawPromise:null};return this.mountedPages.set(e,c),c}async locate(e,t){let o=++this.searchCounter;this.indexing=!1,this.pendingQuote=null;let a=as({hasBoxes:this.highlightRects.length>0,targetPage:Kt(this.pageNumber,e.doc.numPages),quote:this.quote,isInitialLoad:t});switch(a.kind){case"boxes":case"page":{this.currentPageMatches.clear(),this.clearAllHighlights(),this.currentPage=a.page;let i=a.kind==="boxes";if(this.pendingEvidenceScroll=i,await this.updateComplete,e!==this.pdf||o!==this.searchCounter)return;(!i||!this.isPageVisible(a.page))&&this.scrollToPage(a.page);let s=await this.ensureDrawn(e,a.page);if(!s||e!==this.pdf||o!==this.searchCounter)return;i&&this.pendingEvidenceScroll&&this.applyHighlightsOnPage(e,s,!0);return}case"scoped":{let i=await this.searchNearPage(e,a.quote,a.page);if(e!==this.pdf||o!==this.searchCounter)return;if(i){await this.showSearchMatch(e,i,o);return}if(a.showFirst&&(this.clearAllHighlights(),!await this.showPage(e,a.page,o)))return;await this.searchDocument(e,a.quote,o);return}case"search":if(a.showFirst&&(this.clearAllHighlights(),!await this.showPage(e,1,o)))return;await this.searchDocument(e,a.quote,o);return;case"clear":if(this.currentPageMatches.clear(),this.clearAllHighlights(),this.pendingEvidenceScroll=!1,a.firstLoad){if(!await this.showPage(e,1,o))return;this.readAllPages(e)}return;default:return}}async showPage(e,t,o){return this.currentPage=t,await this.updateComplete,e!==this.pdf||o!==this.searchCounter?!1:(this.scrollToPage(t),await this.ensureDrawn(e,t),e===this.pdf&&o===this.searchCounter)}async showSearchMatch(e,t,o){this.currentPageMatches=new Map(t.pageMatches),this.clearAllHighlights();let a=t.initialPage;if(this.currentPage=a,this.pendingEvidenceScroll=!0,await this.updateComplete,e!==this.pdf||o!==this.searchCounter)return;this.isPageVisible(a)||this.scrollToPage(a);let i=[...this.currentPageMatches.keys()].sort((l,c)=>l-c),s=new Set(i);for(let l of i){let c=await this.ensureDrawn(e,l,s);if(e!==this.pdf||o!==this.searchCounter)return;c&&(l!==a||this.pendingEvidenceScroll)&&this.applyHighlightsOnPage(e,c,l===a&&this.pendingEvidenceScroll)}}async pageItems(e,t){let o=e.cached.pages.get(t);if(o)return o.items;let a=await e.doc.getPage(t),i=us((await a.getTextContent()).items);return $o(e.cached,{pageNumber:t,items:i}),i}sendPageToWorker(e,t){!this.worker||this.workerPages.has(e)||(this.workerPages.add(e),this.worker.postMessage({type:"INDEX_PAGE",pageNumber:e,items:t}))}async searchNearPage(e,t,o){let a=new Gt;try{for(let i of[o,o+1]){if(i>e.doc.numPages)break;let s=await this.pageItems(e,i);if(e!==this.pdf)return null;a.indexPage(i,s)}}catch{return null}return a.search(t)}readAllPages(e){return this.allPagesRead??=(async()=>{try{for(let t=1;t<=e.doc.numPages;t++){let o=await this.pageItems(e,t);if(e!==this.pdf)return;this.sendPageToWorker(t,o)}}catch{e===this.pdf&&(this.allPagesRead=null)}})(),this.allPagesRead}async searchDocument(e,t,o){this.indexing=!0,await new Promise(a=>setTimeout(a,0)),await this.readAllPages(e),o===this.searchCounter&&(this.pendingQuote=t,this.worker?this.worker.postMessage({type:"SEARCH",quote:t,searchId:o}):this.searchOnMainThread(e,t,o))}searchOnMainThread(e,t,o){let a=new Gt,i=[...e.cached.pages.values()].sort((c,d)=>c.pageNumber-d.pageNumber);for(let c of i)a.indexPage(c.pageNumber,c.items);let s=a.search(t),l={};for(let[c,d]of s?.pageMatches??[])l[c]=Array.from(d);this.handleSearchResult({type:"SEARCH_RESULT",searchId:o,found:s!==null,...s?{initialPage:s.initialPage,pageMatches:l}:{}})}handleSearchResult(e){if(!e||e.type!=="SEARCH_RESULT"||e.searchId!==this.searchCounter)return;this.indexing=!1;let t=this.pdf;if(t&&e.found&&e.initialPage&&e.pageMatches){let o=new Map;for(let[a,i]of Object.entries(e.pageMatches))o.set(Number(a),new Set(i));this.showSearchMatch(t,{initialPage:e.initialPage,pageMatches:o},e.searchId)}else this.currentPageMatches.clear(),this.clearAllHighlights(),this.pendingEvidenceScroll=!1,this.reportNoMatch()}clearAllHighlights(){for(let e of this.mountedPages.values())Ge(e.textLayer)}activeEvidencePage(e){return this.highlightRects.length>0?Kt(this.pageNumber,e.doc.numPages):this.currentPageMatches.keys().next().value??null}applyHighlightsOnPage(e,t,o){if(!t.viewport)return;let a=o&&this.hasVisibleScrollBox();if(this.highlightRects.length>0&&Kt(this.pageNumber,e.doc.numPages)===t.pageNum){let s=rs(t.textLayer,this.highlightRects.map(l=>ns(l,this.turn)),t.viewport,this.isFigure);a?(this.scrollEvidenceIntoView(s),this.pendingEvidenceScroll=!1):o&&this.scheduleRevealCheck();return}let i=this.currentPageMatches.get(t.pageNum);if(i&&i.size>0){let s=ts(t.textLayer,i);a?(this.scrollEvidenceIntoView(s),this.pendingEvidenceScroll=!1):o&&this.scheduleRevealCheck()}else Ge(t.textLayer)}async ensureDrawn(e,t,o){let a=this.ensureMounted(t,o);if(!a)return null;let i=this.expectedDrawParams(e,t);if(a.drawn&&Lo(a.drawn,i))return a;for((!a.drawPromise||!a.target||!Lo(a.target,i))&&this.startDraw(e,a);a.drawPromise&&e===this.pdf&&this.mountedPages.get(t)===a;)await a.drawPromise;return this.mountedPages.get(t)??null}startDraw(e,t){t.target=this.expectedDrawParams(e,t.pageNum);let o=this.drawMountedPage(e,t).finally(()=>{t.drawPromise===o&&(t.drawPromise=null)});return t.drawPromise=o,o}async drawMountedPage(e,t){let o=++t.drawGeneration,a=()=>e!==this.pdf||o!==t.drawGeneration||!this.mountedPages.has(t.pageNum);t.renderTask&&(t.renderTask.cancel(),t.renderTask=null);let i;try{i=await e.doc.getPage(t.pageNum)}catch{return}if(a())return;let s=(i.rotate+this.turn)%360,l=this.turn%180!==0,c=this.pageBaseSizes.get(t.pageNum);if(!c){let k=i.getViewport({scale:1,rotation:s});c={width:l?k.height:k.width,height:l?k.width:k.height},this.pageBaseSizes.set(t.pageNum,c)}let d=this.pageScale(c,this.effectiveRoom()),u=jt();t.target={scale:d,turn:this.turn,dpr:u};let h=i.getViewport({scale:d,rotation:s}),m=this.scrollBox(),g=t.wrapper.offsetHeight,f=m?.scrollTop??0;if(t.wrapper.style.width=`${h.width}px`,t.wrapper.style.height=`${h.height}px`,this.programmaticScroll!==null&&m&&m.clientHeight>0&&t.wrapper.offsetHeight!==g){let k=this.programmaticScroll;if(k.kind==="page"&&!this.pendingEvidenceScroll)this.scrollToPage(this.currentPage);else{let P=m.scrollTop,ge=k.to+(P-f),rr=k.kind==="evidence"&&!this.pendingEvidenceScroll&&Math.abs(P-ge)>4?this.activeEvidencePage(e):null,S=rr!==null?this.mountedPages.get(rr)?.textLayer.querySelector(".evidence-box")??null:null;if(S)this.scrollEvidenceIntoView(S);else{let C=Math.min(k.from,k.to,ge,P),ce=Math.max(k.from,k.to,ge,P);this.programmaticScroll=k.to>=k.from?{from:C,to:ce,kind:k.kind}:{from:ce,to:C,kind:k.kind}}}}let b=Uu(h,u);t.canvas.width=b.width,t.canvas.height=b.height,t.canvas.style.width=`${h.width}px`,t.canvas.style.height=`${h.height}px`;let y=t.canvas.getContext("2d");if(y){let k=i.render({canvasContext:y,viewport:h,transform:b.transform});t.renderTask=k;try{await k.promise}catch{return}finally{t.renderTask===k&&(t.renderTask=null)}}if(a())return;let x;try{x=await i.getTextContent()}catch{return}if(a())return;if(t.viewport=h,t.drawn={scale:d,turn:this.turn,dpr:u},this.populateTextLayer(t.textLayer,x.items,h,d),!e.cached.pages.has(t.pageNum)){let k=us(x.items);$o(e.cached,{pageNumber:t.pageNum,items:k}),this.sendPageToWorker(t.pageNum,k)}let N=this.pendingEvidenceScroll&&t.pageNum===this.activeEvidencePage(e);this.applyHighlightsOnPage(e,t,N)}populateTextLayer(e,t,o,a){e.textContent="";let i=window.pdfjsLib;for(let s of t){let l=document.createElement("span");if(l.textContent=s.str||"",s.transform&&i&&i.Util){let c=i.Util.transform(o.transform,s.transform),{left:d,top:u,fontHeight:h,angle:m}=os(c);l.style.left=`${d}px`,l.style.top=`${u}px`,l.style.fontSize=`${h}px`,m!==0&&(l.style.transform=`rotate(${m}rad)`),s.width&&(l.style.width=`${s.width*a}px`)}e.appendChild(l)}}handlePrevPage(){this.currentPage<=1||!this.pdf||(this.pendingEvidenceScroll=!1,this.currentPage--,this.scrollToPage(this.currentPage),this.ensureDrawn(this.pdf,this.currentPage))}handleNextPage(){!this.pdf||this.currentPage>=this.pdf.doc.numPages||(this.pendingEvidenceScroll=!1,this.currentPage++,this.scrollToPage(this.currentPage),this.ensureDrawn(this.pdf,this.currentPage))}handleRotate(){this.turn=(this.turn+90)%360;let e=this.pdf?this.activeEvidencePage(this.pdf):null;e!==null&&this.isPageVisible(e)&&(this.pendingEvidenceScroll=!0),this.redrawLayout()}displayFileName(){let e=this.sourceLabel.trim();return e&&e!=="Source PDF"?e:this.pdfUrl.trim().replace(/^.*\/+/,"")||"Source PDF"}formatLoadError(e){let t=this.displayFileName();if(e instanceof Error)switch(e.name){case"MissingPDFException":return`Missing file: ${t}`;case"PasswordException":return`Password-protected PDF: ${t}`;case"InvalidPDFException":return`Invalid or corrupted PDF: ${t}`;case"UnexpectedResponseException":if(e.status===413)return`File too large to preview: ${t}`;break;default:break}return`Unable to open PDF: ${t}`}renderPagePlaceholders(e){if(!e||e.doc.numPages<=0)return Hr;let t=this.effectiveRoom(),o=[];for(let a=1;a<=e.doc.numPages;a++){let{width:i,height:s}=this.placeholderDimensions(e,a,t);o.push(bt`
        <div
          class="page-wrapper"
          data-page=${a}
          style=${`width: ${i}px; height: ${s}px;`}
        ></div>
      `)}return o}render(){let e=this.loadTask.status===Iu.ERROR,t=e?this.formatLoadError(this.loadTask.error):"",o=this.pdf?.doc.numPages??0,a=!!this.pdfUrl&&!e&&!this.pdf,i=a||this.indexing,s=a?"Loading PDF\u2026":"Finding quote in PDF\u2026";return bt`
      <curated-dataset-source-frame .label=${this.sourceLabel}>
        ${this.pdfUrl&&!e?bt`
              <div slot="controls" class="page-controls">
                <agys-button
                  variant="ghost"
                  icon-only
                  leading-icon="chevron_left"
                  label="Previous page"
                  tooltip="Previous page"
                  ?disabled=${this.currentPage<=1||i}
                  @click=${this.handlePrevPage}
                ></agys-button>
                <span class="page-indicator">
                  ${o>0?`Page ${this.currentPage} / ${o}`:"Loading\u2026"}
                </span>
                <agys-button
                  variant="ghost"
                  icon-only
                  leading-icon="chevron_right"
                  label="Next page"
                  tooltip="Next page"
                  ?disabled=${this.currentPage>=o||i}
                  @click=${this.handleNextPage}
                ></agys-button>
                <agys-button
                  variant="ghost"
                  icon-only
                  leading-icon="rotate_right"
                  label="Rotate pages clockwise"
                  tooltip="Rotate pages clockwise"
                  ?disabled=${i}
                  @click=${this.handleRotate}
                ></agys-button>
              </div>
            `:Hr}
        <slot name="actions" slot="actions"></slot>
        <agys-alert class="load-error" .message=${t}></agys-alert>
        ${this.pdfUrl?e?Hr:bt`
                <div class="viewer-viewport">
                  <div role="status" aria-live="polite">
                    ${i?bt`
                          <div class="loading-overlay">
                            <div class="spinner"></div>
                            <span>${s}</span>
                          </div>
                        `:Hr}
                  </div>
                  <div
                    class="viewer-scroll"
                    tabindex="0"
                    role="region"
                    aria-label="PDF pages"
                    @wheel=${this.onWheel}
                    @scroll=${this.onScroll}
                  >
                    ${this.renderPagePlaceholders(this.pdf)}
                  </div>
                </div>
              `:bt`<div class="empty-state">
              No PDF available for this source.
            </div>`}
      </curated-dataset-source-frame>
    `}};oe.styles=[yt,Du`
    :host {
      /* PDF pages are physical white paper in both light and dark modes (DESIGN.md §4.1). */
      --cdv-pdf-paper: #ffffff;
    }

    .page-controls {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }

    .page-indicator {
      font-family: var(--agys-font-mono);
      font-size: 11px;
      color: var(--agys-ink-soft);
      font-variant-numeric: tabular-nums;
      min-width: 70px;
      text-align: center;
    }

    .load-error:not([empty]) {
      margin: var(--agys-space-4);
    }

    .viewer-viewport {
      position: relative;
      display: flex;
      flex-direction: column;
      flex: 1;
      min-height: 0;
    }

    .viewer-scroll {
      flex: 1;
      min-height: 0;
      overflow: auto;
      /* Keeps the room for the page the same whether or not it scrolls, so a
         page drawn to fit does not then overflow by a scrollbar. */
      scrollbar-gutter: stable;
      display: flex;
      flex-direction: column;
      align-items: safe center;
      justify-content: flex-start;
      gap: var(--agys-space-3);
      padding: var(--agys-space-4);
      position: relative;
    }

    .viewer-scroll:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }

    .page-wrapper {
      position: relative;
      flex: none;
      background: var(--cdv-pdf-paper);
      box-shadow: var(--agys-lift-2);
      border-radius: var(--agys-radius-sm);
      overflow: clip;
    }

    canvas {
      display: block;
    }

    .textLayer {
      position: absolute;
      left: 0;
      top: 0;
      right: 0;
      bottom: 0;
      overflow: hidden;
      line-height: 1;
      user-select: text;
    }

    .textLayer span {
      color: transparent;
      position: absolute;
      white-space: pre;
      cursor: text;
      transform-origin: 0% 0%;
    }

    .evidence-box {
      border-radius: 2px;
      box-sizing: border-box;
      background: var(--cdv-target-cell);
      border: 2px solid var(--agys-accent);
    }

    .evidence-box.figure {
      background: transparent;
      border: 2px dashed var(--agys-accent);
    }

    .loading-overlay {
      position: absolute;
      inset: 0;
      background: color-mix(in srgb, var(--agys-canvas) 78%, transparent);
      backdrop-filter: blur(1px);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 10px;
      z-index: 20;
      color: var(--agys-ink);
      font-size: 13px;
      font-weight: 500;
    }

    .spinner {
      width: 24px;
      height: 24px;
      border: 2.5px solid var(--agys-card-edge);
      border-top-color: var(--agys-accent);
      border-radius: 50%;
      animation: spin 0.75s linear infinite;
    }

    @keyframes spin {
      to {
        transform: rotate(360deg);
      }
    }

    @media (prefers-reduced-motion: reduce) {
      .spinner {
        animation: none;
      }
    }
  `],p([Br({type:String})],oe.prototype,"pdfUrl",2),p([Br({type:Number})],oe.prototype,"pageNumber",2),p([Br({attribute:!1})],oe.prototype,"highlightRects",2),p([Br({type:Boolean})],oe.prototype,"isFigure",2),p([cs()],oe.prototype,"currentPage",2),p([cs()],oe.prototype,"indexing",2),oe=p([_u("curated-dataset-pdf-pane")],oe);import{consume as dp}from"@lit/context";import{initialState as up,Task as pp,TaskStatus as Ps}from"@lit/task";import{css as hp,html as j,nothing as Oo}from"lit";import{customElement as mp,property as $s,state as xt}from"lit/decorators.js";import{createRef as fp,ref as gp}from"lit/directives/ref.js";function Ao(r){let e=(r.startsWith("\uFEFF")?r.slice(1):r).split(/\r\n|\r|\n/).slice(0,10).join(`
`),t=0,o=0,a=0;for(let i=0;i<e.length;i++){let s=e[i];s===","?t++:s==="	"?o++:s===";"&&a++}return o>0&&o>=t?"	":a>t?";":","}function ps(r,n=Ao(r)){let e=r.startsWith("\uFEFF")?r.slice(1):r;if(e.length===0)return[];let t=[],o=[],a="",i=!1;for(let l=0;l<e.length;l++){let c=e[l];if(i){c==='"'?e[l+1]==='"'?(a+='"',l++):i=!1:a+=c;continue}if(c==='"'){i=!0;continue}if(c===n){o.push(a),a="";continue}if(c==="\r"||c===`
`){c==="\r"&&e[l+1]===`
`&&l++,o.push(a),t.push(o),o=[],a="";continue}a+=c}(a.length>0||o.length>0)&&(o.push(a),t.push(o));let s=0;for(let l of t)l.length>s&&(s=l.length);return s===0?[]:t.map((l,c)=>{let d=l.slice();for(;d.length<s;)d.push("");return{rowNumber:c+1,cells:d}})}var Ur=null,Wr=class{constructor(n){this.importModule=n;this.value=void 0;this.pending=null}peek(){return this.value}load(){let n=this.peek();return n!==void 0?Promise.resolve(n):(this.pending??=Promise.resolve().then(()=>this.importModule()).then(e=>this.value=e,()=>this.value=null),this.pending)}},hs=new Wr(()=>import("@tanstack/lit-virtual")),ms=new Wr(()=>import("@tanstack/lit-table"));async function qr(){return Ur||(Ur=import("xlsx").catch(r=>{throw Ur=null,r})),Ur}function Gr(){return hs.peek()}function Kr(){return hs.load()}function fs(){return ms.peek()}function gs(){return ms.load()}function Io(r){if(!Number.isInteger(r)||r<0)return"";let n=r,e="";for(;n>=0;)e=String.fromCharCode(65+n%26)+e,n=Math.floor(n/26)-1;return e}function Do(r){if(!r)return null;let n=/^\$?([A-Za-z]+)\$?([1-9]\d*)$/.exec(r.trim());if(!n)return null;let e=n[1].toUpperCase(),t=Number(n[2]);if(!Number.isSafeInteger(t)||t<1)return null;let o=0;for(let a=0;a<e.length;a++)o=o*26+(e.charCodeAt(a)-64);return{row:t,col:o-1}}function Wu(r,n,e){let t=`${Io(e)}${n+1}`,o=r[t];return!o||typeof o!="object"?"":typeof o.w=="string"?o.w:o.v!==void 0&&o.v!==null?String(o.v):""}function ys(r,n){let e=r["!ref"];if(!e)return{rows:[]};let t=n.decode_range(e),o={s:{r:0,c:0},e:{r:Math.max(0,t.e.r),c:Math.max(0,t.e.c)}},a=n.sheet_to_json(r,{header:1,defval:"",raw:!1,blankrows:!0,range:o}),i=Math.max(a.length,o.e.r+1),s=o.e.c+1;for(let d of a)Array.isArray(d)&&d.length>s&&(s=d.length);if(i===0||s===0)return{rows:[]};let l=Array.from({length:i},(d,u)=>{let h=Array.isArray(a[u])?a[u]:[];return Array.from({length:s},(m,g)=>{let f=h[g];return f==null?"":String(f)})}),c=r["!merges"];if(Array.isArray(c))for(let d of c){let u=l[d.s.r]?.[d.s.c]||Wu(r,d.s.r,d.s.c);if(u)for(let h=d.s.r;h<=Math.min(d.e.r,i-1);h++)for(let m=d.s.c;m<=Math.min(d.e.c,s-1);m++)l[h][m]||(l[h][m]=u)}return{rows:l.map((d,u)=>({rowNumber:u+1,cells:d}))}}function vs(r){let n=new Set;if(!r)return n;for(let e of Object.values(r.cellCoordinates)){let t=Do(e);t&&n.add(`${t.row}:${t.col}`)}return n}import{css as qu}from"lit";var jr=qu`
  .note-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--agys-space-2);
    padding: var(--agys-space-1) var(--agys-space-3);
    font-size: 11px;
    font-weight: 500;
    background: var(--agys-warn-soft);
    color: var(--agys-warn-ink);
    flex-shrink: 0;
  }
`;import{html as sp,nothing as lp}from"lit";import{styleMap as cp}from"lit/directives/style-map.js";var ws=250,No=36,Jt=480,_o=7.5,bs=24,Gu=52,Ku=48,ju=40,Ju=56,Xu=64,Yu=320,Qu=360,Zu=20,ep=28,tp=30,rp=28;function np(r){let n=r;for(;n.subHeaders.length===1;)n=n.subHeaders[0];return n.subHeaders.length===0?n:null}function xs(r){let n=r.length,e=[],t=new Set;r.forEach((l,c)=>{let d=0;for(let u of l.headers){let h=d;if(d+=u.colSpan,u.isPlaceholder||t.has(u.column.id))continue;let m=Math.min(Math.max(u.column.depth,0),c),g=n-m;if(u.subHeaders.length===0){e.push({header:u,kind:"leaf",row:m,rowSpan:g,start:h});continue}let f=np(u);f&&f.column.id===Nt(u.column.id)?(t.add(f.column.id),e.push({header:u,kind:"summary",row:m,rowSpan:g,start:h})):e.push({header:u,kind:"group",row:m,rowSpan:1,start:h})}});let o=new Set(e.map(l=>l.row)),a=[0];for(let l=0;l<n;l++)a.push(a[l]+(o.has(l)?1:0));let i=Array.from({length:a[n]},()=>[]),s=r[0]?.headers.reduce((l,c)=>l+c.colSpan,0)??0;e.sort((l,c)=>l.start-c.start);for(let l of e)i[a[l.row]].push({header:l.header,kind:l.kind,colSpan:l.header.colSpan,rowSpan:a[l.row+l.rowSpan]-a[l.row],atEnd:l.start+l.header.colSpan>=s});return i}function op(r){if(r.length===0)return 0;let n=[...r].sort((e,t)=>e-t);return n[Math.ceil(n.length*9/10)-1]}function ap(r){let n=0;for(let e of r)n=Math.max(n,e.length);return n}function ip(r){switch(r.role){case"index":return Math.max(Ku,Math.round(ap(r.samples)*_o+bs));case"expand":return ju;case"source":return Ju;default:{let n=r.label.length*_o+Gu,e=op(r.samples.map(a=>a.length))*_o,t=Math.round(Math.max(n,e)+bs),o=r.role==="summary"?Qu:Yu;return Math.min(o,Math.max(Xu,t))}}}function Ss(r){let n={};for(let e of r)n[e.id]=ip(e);return n}function ks(r,n){let e={},t=0;for(let o of r){e[o]=t;let a=n[o];t+=typeof a=="number"&&Number.isFinite(a)?a:0}return e}function Rs(r,n){let e=[];for(let t of r)e.push({kind:"record",key:`r:${t.id}`,row:t}),n[t.id]===!0&&ee(t.original)&&e.push({kind:"detail",key:`d:${t.id}`,row:t});return e}function Cs(r){if(r?.kind!=="detail")return No;let{record:n,arrayPaths:e}=r.row.original,t=Zu;for(let o of e){let a=R(n,o),i=Array.isArray(a)?a.length:0;if(t+=ep+tp+rp*i,t>=Jt)return Jt}return Math.min(t,Jt)}function Ts(r,n){return r.length===0?{top:0,bottom:Math.max(0,n)}:{top:Math.max(0,r[0].start),bottom:Math.max(0,n-r[r.length-1].end)}}function Jr(r,n,e){if(!n){let o=[];for(let a=0;a<r;a++)o.push({key:e(a),index:a,start:0,end:0,size:0,lane:0});return{items:o,top:0,bottom:0}}let t=n.getVirtualItems();return{items:t,...Ts(t,n.getTotalSize())}}function wt(r,n){return r<=0?lp:sp`
    <tr class="spacer-row" aria-hidden="true">
      <td colspan=${n} style=${cp({height:`${r}px`})}></td>
    </tr>
  `}function Es(r){let n=e=>e.isConnected&&e.offsetHeight>0;return e=>{if(!e)return;let t=()=>{n(e)&&r()?.measureElement(e)};n(e)?t():requestAnimationFrame(t)}}var Xr=28,yp=12,Yr="Unable to load file (malformed or too large file).";function Vo(r){let n=r.trim().toLowerCase();return n.endsWith(".xlsx")||n.endsWith(".xls")}async function vp(r,n){if(!Vo(r)){let s=await n.fetchText(r);if(s===null||s.length>Bt)throw new Error(Yr);let l=ps(s,Ao(s));return{sheetNames:["Sheet1"],sheets:new Map([["Sheet1",l]])}}let e=await n.fetchBinary(r,Rr);if(e===null||e.byteLength>Rr)throw new Error(Yr);let t;try{t=await qr()}catch{throw new Error(Yr)}let o;try{o=t.read(e,{type:"array"})}catch{throw new Error(Yr)}let a=o.SheetNames??[],i=new Map;for(let s of a){let l=o.Sheets[s];i.set(s,l?ys(l,t.utils).rows:[])}return{sheetNames:a,sheets:i}}var U=class extends ne{constructor(){super();this.fileAccess=A;this.file="";this.tableLocator=null;this.activeSheet="";this.missingSheetNote=null;this.targetRowNumber=null;this.targetCells=new Set;this.virtualSettled=!1;this.scrollRef=fp();this.loadTask=new pp(this,{task:([e,t])=>e?vp(e,t):up,args:()=>[this.file,this.fileAccess],onComplete:e=>{this.activeSheet="",this.selectPreferredSheet(e.sheetNames),this.locateAndScroll(e)}});this.sourceLabel="Source Table"}connectedCallback(){super.connectedCallback(),this.attachVirtualizer()}attachVirtualizer(){if(this.virtualSettled)return;let e=Gr();if(e===void 0){Kr().then(()=>{this.attachVirtualizer()});return}e&&(this.rowVirtualizer=new e.VirtualizerController(this,{count:0,getScrollElement:()=>this.scrollRef.value??null,estimateSize:()=>Xr,overscan:yp,initialRect:{width:800,height:600}})),this.virtualSettled=!0}get loaded(){return this.loadTask.status===Ps.COMPLETE?this.loadTask.value:void 0}willUpdate(e){let t=this.loaded;t&&(e.has("quote")||e.has("tableLocator")||e.has("searchTriggerId"))&&this.selectPreferredSheet(t.sheetNames);let o=this.rowVirtualizer?.getVirtualizer();o?.setOptions({...o.options,count:t?.sheets.get(this.activeSheet)?.length??0,enabled:!0})}updated(e){let t=this.loaded;t&&!e.has("file")&&(e.has("quote")||e.has("tableLocator")||e.has("searchTriggerId")||e.has("virtualSettled")&&this.virtualSettled)&&this.locateAndScroll(t)}selectPreferredSheet(e){if(this.missingSheetNote=null,e.length===0){this.activeSheet="";return}let t=this.tableLocator?.sheetName?.trim();if(t){let o=e.find(s=>s===t);if(o){this.activeSheet=o;return}let a=t.toLowerCase(),i=e.find(s=>s.toLowerCase()===a);if(i){this.activeSheet=i;return}this.activeSheet=e[0],Vo(this.file)&&(this.missingSheetNote=`Sheet ${t} not found`);return}(!this.activeSheet||!e.includes(this.activeSheet))&&(this.activeSheet=e[0])}effectiveLocatorForSheet(e){if(!this.tableLocator)return null;let t=this.tableLocator.sheetName?.trim();return!t||!Vo(this.file)?this.tableLocator:this.missingSheetNote?null:t.toLowerCase()===e.toLowerCase()?this.tableLocator:null}resolveTargetRowNumber(e){if(!e)return null;if(e.rowIndex!==null&&e.rowIndex>=1)return e.rowIndex;for(let t of Object.values(e.cellCoordinates)){let o=Do(t);if(o)return o.row}return null}async locateAndScroll(e,t=!0){let o=e.sheets.get(this.activeSheet)??[],a=this.effectiveLocatorForSheet(this.activeSheet),i=this.resolveTargetRowNumber(a),s=vs(a);this.targetRowNumber=i,this.targetCells=s;let l=()=>{t&&this.tableLocator&&this.reportNoMatch()};if(i===null&&s.size===0){l();return}await this.updateComplete;let c=i!==null?o.findIndex(u=>u.rowNumber===i):-1;this.rowVirtualizer&&c>=0&&(this.rowVirtualizer.getVirtualizer().scrollToOffset(Math.max(0,c*Xr)),await this.updateComplete);let d=this.renderRoot.querySelector("td.target-cell")??this.renderRoot.querySelector("tr.target-row");if(!d){l();return}typeof d.scrollIntoView=="function"&&d.scrollIntoView({behavior:"smooth",block:"center",inline:"center"})}handleSheetClick(e,t){t!==this.activeSheet&&(this.activeSheet=t,this.scrollRef.value&&(this.scrollRef.value.scrollTop=0),this.locateAndScroll(e,!1))}renderSheetTabs(e){return e.sheetNames.length<=1?Oo:j`
      <div class="sheet-tabs-bar">
        <agys-tabs
          aria-label="Workbook sheets"
          .value=${this.activeSheet}
          @change=${t=>{this.handleSheetClick(e,t.target.value)}}
        >
          ${e.sheetNames.map(t=>j`<agys-tab value=${t}>${t}</agys-tab>`)}
        </agys-tabs>
      </div>
    `}renderGrid(e){if(e.length===0)return j`<div class="empty-state">This sheet is empty.</div>`;let t=0;for(let l of e)l.cells.length>t&&(t=l.cells.length);let o=[];for(let l=0;l<t;l++)o.push(Io(l));let{items:a,top:i,bottom:s}=Jr(e.length,this.rowVirtualizer?.getVirtualizer(),l=>e[l].rowNumber);return j`
      <div class="grid-scroll" ${gp(this.scrollRef)}>
        <table class="sheet-grid">
          <thead>
            <tr>
              <th class="corner-header">#</th>
              ${o.map(l=>j`<th>${l}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${wt(i,t+1)}
            ${a.map(l=>{let c=e[l.index],d=this.targetRowNumber===c.rowNumber;return j`
                <tr
                  class=${d?"target-row evidence-row":""}
                  data-row-index=${c.rowNumber}
                >
                  <td class="row-gutter">${c.rowNumber}</td>
                  ${o.map((u,h)=>{let m=c.cells[h]??"",g=this.targetCells.has(`${c.rowNumber}:${h}`);return j`
                      <td
                        class=${g?"target-cell evidence-cell":""}
                        data-cell=${`${u}${c.rowNumber}`}
                        title=${m}
                      >
                        ${m}
                      </td>
                    `})}
                </tr>
              `})}
            ${wt(s,t+1)}
          </tbody>
        </table>
      </div>
    `}renderBody(){if(!this.file)return j`<div class="empty-state">No table file loaded.</div>`;let e=j`<div class="empty-state">Loading table…</div>`;return this.loadTask.render({initial:()=>e,pending:()=>e,error:()=>Oo,complete:t=>this.virtualSettled?j`
              ${this.renderSheetTabs(t)}
              ${this.renderGrid(t.sheets.get(this.activeSheet)??[])}
            `:e})}render(){let e=this.loadTask.status===Ps.ERROR,t=e?this.loadTask.error:null,o=e?t instanceof Error?t.message:"Failed to load table":"",a=!!(this.missingSheetNote&&this.loaded);return j`
      <curated-dataset-source-frame .label=${this.sourceLabel}>
        <slot name="actions" slot="actions"></slot>
        <div role="status">
          ${a?j`<div class="note-banner">
                <span>${this.missingSheetNote}</span>
              </div>`:Oo}
        </div>
        <agys-alert class="load-error" .message=${o}></agys-alert>
        ${this.renderBody()}
      </curated-dataset-source-frame>
    `}};U.styles=[yt,jr,hp`
      :host {
        font-family: var(--agys-font);
      }

      .load-error:not([empty]) {
        margin: var(--agys-space-4) var(--agys-space-4) 0;
      }

      .sheet-tabs-bar {
        display: flex;
        align-items: center;
        padding: var(--agys-space-1) var(--agys-space-3);
        background: var(--agys-sunken);
        overflow-x: auto;
        flex-shrink: 0;
      }

      /* Grows with its sheets, so the bar scrolls all the tabs. */
      .sheet-tabs-bar agys-tabs {
        flex: none;
        max-width: none;
      }

      .grid-scroll {
        flex: 1;
        min-height: 0;
        overflow: auto;
        position: relative;
        background: var(--agys-canvas);
      }

      table.sheet-grid {
        border-collapse: separate;
        border-spacing: 0;
        min-width: 100%;
        font-size: 12px;
        color: var(--agys-ink);
      }

      thead {
        position: sticky;
        top: 0;
        z-index: 3;
      }

      th {
        box-sizing: border-box;
        height: ${Xr}px;
        padding: var(--agys-space-1) var(--agys-space-2);
        background-color: var(--agys-canvas);
        background-image: linear-gradient(
          var(--agys-sunken),
          var(--agys-sunken)
        );
        border-right: 1px solid var(--cdv-row-line);
        border-bottom: 1px solid var(--agys-rule);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 600;
        text-align: center;
        user-select: none;
        white-space: nowrap;
      }

      th.corner-header {
        position: sticky;
        left: 0;
        z-index: 4;
        width: 44px;
        min-width: 44px;
        border-right: 1px solid var(--agys-rule);
      }

      td {
        box-sizing: border-box;
        height: ${Xr}px;
        max-width: 320px;
        padding: var(--agys-space-1) var(--agys-space-2);
        border-right: 1px solid var(--cdv-row-line);
        border-bottom: 1px solid var(--cdv-row-line);
        background-color: var(--agys-canvas);
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        vertical-align: middle;
      }

      td.row-gutter {
        position: sticky;
        left: 0;
        z-index: 2;
        width: 44px;
        min-width: 44px;
        text-align: right;
        padding: var(--agys-space-1) var(--agys-space-2);
        background-image: linear-gradient(
          var(--agys-sunken),
          var(--agys-sunken)
        );
        border-right: 1px solid var(--agys-rule);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-variant-numeric: tabular-nums;
        user-select: none;
      }

      tr.target-row td {
        background-image: linear-gradient(
          var(--agys-accent-soft),
          var(--agys-accent-soft)
        );
      }

      tr.target-row td.row-gutter {
        color: var(--agys-accent-ink);
        font-weight: 600;
      }

      td.target-cell,
      tr.target-row td.target-cell {
        background-image: linear-gradient(
          var(--cdv-target-cell),
          var(--cdv-target-cell)
        );
        outline: 2px solid var(--agys-accent);
        outline-offset: -2px;
        font-weight: 600;
      }

      tr.spacer-row td {
        padding: 0;
        border: none;
        background: transparent;
      }
    `],p([dp({context:_,subscribe:!0}),xt()],U.prototype,"fileAccess",2),p([$s({type:String})],U.prototype,"file",2),p([$s({attribute:!1})],U.prototype,"tableLocator",2),p([xt()],U.prototype,"activeSheet",2),p([xt()],U.prototype,"missingSheetNote",2),p([xt()],U.prototype,"targetRowNumber",2),p([xt()],U.prototype,"targetCells",2),p([xt()],U.prototype,"virtualSettled",2),U=p([mp("curated-dataset-table-pane")],U);import{consume as bp}from"@lit/context";import{initialState as Fs,Task as Ls,TaskStatus as Qr}from"@lit/task";import{css as wp,html as ae,LitElement as xp,nothing as St}from"lit";import{customElement as Sp,property as kp,state as Zr}from"lit/decorators.js";var he=class extends xp{constructor(){super(...arguments);this.fileAccess=A;this.source=null;this.mode="pdf";this.searchTriggerId=0;this.noMatchWarning=!1;this.textPath=null;this.lastSource=null;this.lastFileAccess=A;this.companionTask=new Ls(this,{task:async([e,t])=>e?{pdfFile:e,access:t,path:await t.textCompanion(e)}:Fs,args:()=>[this.source&&!this.source.textFile?this.source.pdfFile:null,this.fileAccess]});this.textTask=new Ls(this,{task:async([e,t])=>e?await t.fetchText(e,ai)??"":Fs,args:()=>[this.resolveTextPath(),this.fileAccess]});this.onSearchNoMatches=()=>{this.noMatchWarning=!0}}get effectiveTextFile(){if(!this.source)return null;if(this.source.textFile)return this.source.textFile;if(!this.source.pdfFile||this.companionTask.status!==Qr.COMPLETE)return null;let e=this.companionTask.value;return!e||e.pdfFile!==this.source.pdfFile||e.access!==this.fileAccess?null:e.path}get activeView(){let e=this.source;return this.mode==="table"&&e?.tableFile?"table":this.mode==="pdf"&&e?.pdfFile?"pdf":"text"}defaultModeFor(e){return e.tableFile&&!e.pdfFile?"table":e.pdfFile?"pdf":e.tableFile?"table":"text"}syncSourceState(){let e=this.lastSource,t=this.source,o=this.fileAccess!==this.lastFileAccess;if(!(e===t&&!o)&&(this.lastSource=t,this.lastFileAccess=this.fileAccess,this.searchTriggerId++,this.noMatchWarning=!1,(!t||o||t.pdfFile!==e?.pdfFile||t.textFile!==e?.textFile||t.tableFile!==e?.tableFile)&&(this.textPath=null,t&&(this.mode=this.defaultModeFor(t)),t?.pdfFile))){let a=t.pdfFile,i=this.fileAccess,s=i.openUrl(a);i.absolutePath(a).then(()=>{i.openUrl(a)!==s&&this.requestUpdate()})}}resolveTextPath(){this.syncSourceState();let e=this.effectiveTextFile;return!this.source||e===null?this.textPath=null:(this.source.textFile||this.activeView==="text")&&(this.textPath=e),this.textPath}willUpdate(){this.resolveTextPath()}setMode(e){this.mode=e,this.noMatchWarning=!1,this.searchTriggerId++}close(){w(this,"source-close",null)}renderActions(){let e=this.source,t=this.effectiveTextFile,o=[];return e.pdfFile&&o.push({id:"pdf",label:"PDF"}),t&&o.push({id:"text",label:"Text"}),e.tableFile&&o.push({id:"table",label:"Table"}),ae`
      <div class="actions" slot="actions">
        ${o.length>=2?ae`
              <agys-segments
                aria-label="Source format"
                .value=${this.mode}
                @change=${a=>{this.setMode(a.target.value)}}
              >
                ${o.map(a=>ae`
                    <agys-segment value=${a.id}>${a.label}</agys-segment>
                  `)}
              </agys-segments>
            `:St}
        <agys-button
          id="close-source"
          variant="ghost"
          icon-only
          leading-icon="close"
          label="Close source pane"
          tooltip="Close source pane"
          @click=${this.close}
        ></agys-button>
      </div>
    `}render(){let e=this.source;if(!e)return St;let t=this.effectiveTextFile,o=this.activeView,a=o==="table"?e.tableFile:o==="pdf"?e.pdfFile:t,i=a&&this.fileAccess.displayPath(a)||e.label,s=e.columnLabel?ae`
          <div class="context-strip">
            <span class="ctx-col" title=${e.columnLabel}>${e.columnLabel}</span>
            ${e.valueText?ae`<span class="ctx-item" title="Value: ${e.valueText}"
                  ><span class="ctx-prefix">Value:</span> ${e.valueText}</span
                >`:St}
            ${e.quote?ae`<span class="ctx-item" title="Source text: “${e.quote}”"
                  ><span class="ctx-prefix">Source text:</span>
                  <span class="ctx-quote">“${e.quote}”</span></span
                >`:St}
          </div>
        `:St,l=ae`
      ${s}
      <div role="status">
        ${this.noMatchWarning?ae`<div class="note-banner">
              <span>Could not locate exact quote in this file.</span>
            </div>`:St}
      </div>
    `;if(o==="table")return ae`
        ${l}
        <curated-dataset-table-pane
          .file=${e.tableFile}
          .sourceLabel=${i}
          .quote=${e.quote}
          .tableLocator=${e.tableLocator??null}
          .searchTriggerId=${this.searchTriggerId}
          @search-no-matches=${this.onSearchNoMatches}
        >
          ${this.renderActions()}
        </curated-dataset-table-pane>
      `;if(o==="pdf"){let g=this.fileAccess.openUrl(e.pdfFile)??"";return ae`
        ${l}
        <curated-dataset-pdf-pane
          .pdfUrl=${g}
          .quote=${e.quote}
          .sourceLabel=${i}
          .searchTriggerId=${this.searchTriggerId}
          .pageNumber=${e.pageNumber??null}
          .highlightRects=${e.rects??[]}
          .isFigure=${!!e.isFigure}
          @search-no-matches=${this.onSearchNoMatches}
        >
          ${this.renderActions()}
        </curated-dataset-pdf-pane>
      `}let c=t?.trim().toLowerCase()??"",d=c!==""&&!c.endsWith(".md")&&!c.endsWith(".markdown"),u=ma(t),h=this.textTask.status===Qr.COMPLETE?this.textTask.value:void 0,m=this.textTask.status===Qr.INITIAL||this.textTask.status===Qr.PENDING;return ae`
      ${l}
      <curated-dataset-markdown-pane
        .content=${m?"Loading\u2026":h??""}
        .plainText=${d}
        .markupKind=${m?"":u}
        .quote=${m?"":e.quote}
        .sourceLabel=${i}
        .searchTriggerId=${this.searchTriggerId}
        .pageNumber=${e.pageNumber??null}
        @search-no-matches=${this.onSearchNoMatches}
      >
        ${this.renderActions()}
      </curated-dataset-markdown-pane>
    `}};he.styles=[jr,wp`
      :host {
        display: flex;
        flex-direction: column;
        height: 100%;
        width: 100%;
        min-width: 0;
        min-height: 0;
        overflow: hidden;
      }

      .actions {
        display: flex;
        align-items: center;
        gap: 6px;
      }

      .context-strip {
        display: flex;
        flex-wrap: wrap;
        align-items: baseline;
        gap: var(--agys-space-1) var(--agys-space-3);
        padding: var(--agys-space-2) var(--agys-space-3);
        border-bottom: 1px solid var(--agys-rule);
        background: var(--agys-sunken);
        font-size: 11.5px;
        line-height: 1.35;
        flex-shrink: 0;
      }

      .ctx-col,
      .ctx-item {
        min-width: 0;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        color: var(--agys-ink);
      }

      .ctx-col {
        font-weight: 600;
      }

      .ctx-prefix {
        color: var(--agys-ink-soft);
      }

      .ctx-quote {
        color: var(--agys-ink-soft);
        font-style: italic;
      }
    `],p([bp({context:_,subscribe:!0}),Zr()],he.prototype,"fileAccess",2),p([kp({attribute:!1})],he.prototype,"source",2),p([Zr()],he.prototype,"mode",2),p([Zr()],he.prototype,"searchTriggerId",2),p([Zr()],he.prototype,"noMatchWarning",2),he=p([Sp("curated-dataset-source-pane")],he);import{css as Rp,html as Cp,LitElement as Tp}from"lit";import{customElement as Ep,property as en}from"lit/decorators.js";var Xt=120,Ms=5,xe=class extends Tp{constructor(){super(...arguments);this.orientation="horizontal";this.percent=50;this.minPaneSize=Xt;this.dragging=!1;this.startPos=0;this.startPaneSize=0;this.containerSize=0;this.onPointerDown=e=>{if(e.button!==0)return;let t=this.parentElement,o=this.previousElementSibling;if(!t||!o)return;let a=this.orientation==="vertical",i=t.getBoundingClientRect(),s=o.getBoundingClientRect(),l=a?i.width:i.height;l<2*this.minPaneSize||(e.preventDefault(),this.dragging=!0,this.startPos=a?e.clientX:e.clientY,this.startPaneSize=a?s.width:s.height,this.containerSize=l,window.addEventListener("pointermove",this.onPointerMove),window.addEventListener("pointerup",this.onPointerUp),window.addEventListener("pointercancel",this.onPointerUp))};this.onPointerMove=e=>{if(!this.dragging||this.containerSize<=0)return;let o=(this.orientation==="vertical"?e.clientX:e.clientY)-this.startPos,a=this.minPaneSize,i=this.containerSize-a,s=Math.max(a,Math.min(i,this.startPaneSize+o));this.setPercent(Math.round(s/this.containerSize*100))};this.onKeyDown=e=>{let t=this.orientation==="vertical",o=t?"ArrowLeft":"ArrowUp",a=t?"ArrowRight":"ArrowDown";if(e.key!==o&&e.key!==a)return;e.preventDefault();let i=this.parentElement?.getBoundingClientRect(),s=i?t?i.width:i.height:0,l=s>0?Math.min(50,Math.ceil(this.minPaneSize/s*100)):0,c=e.key===a?Ms:-Ms;this.setPercent(Math.max(l,Math.min(100-l,this.percent+c)))};this.onPointerUp=()=>{this.stopDragging()}}connectedCallback(){super.connectedCallback(),this.setAttribute("role","separator"),this.setAttribute("tabindex","0"),this.addEventListener("pointerdown",this.onPointerDown),this.addEventListener("keydown",this.onKeyDown)}updated(e){e.has("orientation")&&this.setAttribute("aria-label",this.orientation==="vertical"?"Resize left and right panes":"Resize top and bottom panes")}disconnectedCallback(){super.disconnectedCallback(),this.removeEventListener("pointerdown",this.onPointerDown),this.removeEventListener("keydown",this.onKeyDown),this.stopDragging()}setPercent(e){e!==this.percent&&(this.percent=e,w(this,"pane-resize",{percent:e}))}stopDragging(){this.dragging&&(this.dragging=!1,window.removeEventListener("pointermove",this.onPointerMove),window.removeEventListener("pointerup",this.onPointerUp),window.removeEventListener("pointercancel",this.onPointerUp))}render(){return Cp`<div class="handle-grip"></div>`}};xe.styles=Rp`
    :host {
      position: relative;
      display: flex;
      align-items: center;
      justify-content: center;
      height: var(--agys-space-2);
      cursor: row-resize;
      flex-shrink: 0;
      user-select: none;
      touch-action: none;
    }

    :host::before {
      content: '';
      position: absolute;
      left: 0;
      right: 0;
      top: 50%;
      border-top: 1px solid var(--agys-rule);
      transform: translateY(-50%);
      transition: border-color 0.12s ease;
    }

    :host([aria-orientation='vertical']) {
      width: var(--agys-space-2);
      height: auto;
      cursor: col-resize;
    }

    :host([aria-orientation='vertical'])::before {
      top: 0;
      bottom: 0;
      left: 50%;
      right: auto;
      border-top: none;
      border-left: 1px solid var(--agys-rule);
      transform: translateX(-50%);
    }

    :host(:hover)::before,
    :host(:focus-visible)::before,
    :host([dragging])::before {
      border-color: var(--agys-accent);
    }

    :host(:focus-visible) {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }

    .handle-grip {
      position: relative;
      width: 28px;
      height: 3px;
      border-radius: 2px;
      background: var(--agys-card-edge-hover);
      transition: background-color 0.12s ease;
    }

    :host([aria-orientation='vertical']) .handle-grip {
      width: 3px;
      height: 28px;
    }

    :host(:hover) .handle-grip,
    :host(:focus-visible) .handle-grip,
    :host([dragging]) .handle-grip {
      background: var(--agys-accent);
    }
  `,p([en({type:String,reflect:!0,attribute:"aria-orientation"})],xe.prototype,"orientation",2),p([en({type:Number,reflect:!0,attribute:"aria-valuenow"})],xe.prototype,"percent",2),p([en({type:Number})],xe.prototype,"minPaneSize",2),p([en({type:Boolean,reflect:!0})],xe.prototype,"dragging",2),xe=p([Ep("curated-dataset-resize-handle")],xe);import{css as Pp,html as $p,LitElement as Fp}from"lit";import{customElement as Lp,property as As}from"lit/decorators.js";import{styleMap as Mp}from"lit/directives/style-map.js";var Ap=1100,tn=450,Ip=8,je=class extends Fp{constructor(){super(...arguments);this.percent=50;this.open=!1;this.layout=new $e(this,Ap)}handleResize(e){this.percent=e.detail.percent}render(){let e=this.layout.isWide,t={"--start-size":`${this.percent}%`};return $p`
      <div class="split ${e?"side-by-side":""}">
        <div class="pane start" style=${Mp(t)}>
          <slot name="start"></slot>
        </div>
        <curated-dataset-resize-handle
          .orientation=${e?"vertical":"horizontal"}
          .percent=${this.percent}
          .minPaneSize=${e?tn:Xt}
          @pane-resize=${this.handleResize}
        ></curated-dataset-resize-handle>
        <div class="pane end">
          <slot name="end"></slot>
        </div>
      </div>
    `}};je.styles=Pp`
    :host {
      display: flex;
      flex: 1;
      min-width: 0;
      min-height: 0;
      overflow: hidden;
    }

    .split {
      display: flex;
      flex-direction: column;
      flex: 1;
      min-width: 0;
      min-height: 0;
      overflow: hidden;
    }

    .split.side-by-side {
      flex-direction: row;
    }

    .pane {
      position: relative;
      display: flex;
      flex-direction: column;
      min-width: 0;
      min-height: 0;
      overflow: hidden;
    }

    .start {
      flex: 0 0 var(--start-size);
      min-height: ${Xt}px;
    }

    .split.side-by-side .start {
      min-height: 0;
      min-width: ${tn}px;
      max-width: calc(100% - ${tn+Ip}px);
    }

    .end {
      flex: 1;
      min-height: ${Xt}px;
    }

    .split.side-by-side .end {
      min-height: 0;
      min-width: ${tn}px;
    }

    :host(:not([open])) .start {
      flex: 1 1 100%;
      max-width: none;
    }

    :host(:not([open])) curated-dataset-resize-handle,
    :host(:not([open])) .end {
      display: none;
    }

    ::slotted(*) {
      flex: 1;
      min-width: 0;
      min-height: 0;
    }
  `,p([As({type:Number})],je.prototype,"percent",2),p([As({type:Boolean,reflect:!0})],je.prototype,"open",2),je=p([Lp("curated-dataset-split-pane")],je);import{consume as Ko}from"@lit/context";import{html as fe,LitElement as Em,nothing as At}from"lit";import{customElement as Pm,state as It}from"lit/decorators.js";import{createRef as Tl,ref as El}from"lit/directives/ref.js";import{repeat as $m}from"lit/directives/repeat.js";import{styleMap as Fm}from"lit/directives/style-map.js";function Dp(r,n){return[...r.filter(e=>n.has(e.id)).sort((e,t)=>n.get(e.id)-n.get(t.id)),...r.filter(e=>!n.has(e.id))]}function Is(r,n){return Dp(r,n).map(e=>e.kind==="group"?{...e,children:Is(e.children,n)}:e)}function Yt(r,n){let e=new Map;return n.forEach((t,o)=>{e.has(t)||e.set(t,o)}),Is(r.roots,e)}function Ds(r,n){let e=ze(r).map(o=>o.id),t=o=>{for(let a of o)a.kind==="group"?(e.push(a.summaryId),t(a.children)):e.push(a.id)};return t(Yt(r,n.columnOrder)),e}function rn(r,n){let e=new Set(n.hiddenColumns);return Yt(r,n.columnOrder).flatMap(Ve).filter(t=>!e.has(t.id))}function _s(r,n,e,t,o){let a=n.byId.get(e),i=n.byId.get(t);if(e===t||!a||!i||a.parentId!==i.parentId)return r;let s=[],l=(c,d)=>{let u=c;if(d===a.parentId){let h=c.filter(f=>f!==a&&f.id!==e),m=h.findIndex(f=>f.id===t),g=c.find(f=>f.id===e)??a;u=[...h.slice(0,o==="before"?m:m+1),g,...h.slice(o==="before"?m:m+1)]}for(let h of u)s.push(h.id),h.kind==="group"&&l(h.children,h.id)};return l(Yt(n,r),null),s}var Ns="INSUFFICIENT_SOURCE_DOCUMENTS";function Os(r,n="dataFile"){let e=V(r),t=Array.isArray(r)?r:["answer","records","data"].map(i=>e?.[i]).find(Array.isArray);if(!t)return{records:[],resultStatus:null,error:`Data file "${n}" is not a JSON list.`};let o=e?.status,a=typeof o=="string"&&o.trim()||null;return{records:wr(t,V),resultStatus:a,error:null}}function nn(r){let n=/^10_(\d{4,9})_(.+)$/.exec(r);if(n)return`10.${n[1]}/${n[2]}`;let e=/^(10\.\d{4,9})_(.+)$/.exec(r);return e?`${e[1]}/${e[2]}`:r}var _p=/^pmc(?:id)?\s*:\s*(\d+)$/i,Np=/^(?:doi|arxiv|pmc(?:id)?|pmid)\s*:\s*/i,Op=/^https?:\/\/(?:(?:dx\.)?doi\.org|(?:(?:www|export)\.)?arxiv\.org\/(?:abs|pdf)|(?:www\.|pmc\.)?ncbi\.nlm\.nih\.gov\/(?:pmc\/)?articles|pubmed\.ncbi\.nlm\.nih\.gov)\//i,Vp=/^(?:figures|images|processed|src|supp|supplementary|tables|unpacked)$/i,zp=/^((?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z-]+)?_\d{7}))v\d+$/;function Hp(r){let n=r.trim(),e=Op.exec(n);if(!e)return n;let t=n.length;for(;t>e[0].length&&n[t-1]==="/";)t--;if(t<=e[0].length)return n;let o=n.slice(e[0].length,t);return o.length>4&&/\.pdf$/i.test(o)?o.slice(0,-4):o}function on(r){let n=r.trim(),e=_p.exec(n);return e?`PMC${e[1]}`:n.replace(Np,"")}function an(r){return nn(on(Hp(r))).toLowerCase().replace(/[^a-z0-9._-]+/g,"_")}function sn(r){return zp.exec(r)?.[1]??r}function Vs(r){let n=new Set,e=new Map;for(let t of r){let o=an(t);if(!o)continue;n.add(o);let a=sn(o);a!==o&&!e.has(a)&&e.set(a,o)}return{keys:n,byArxivBase:e}}function zs(r,n){let e=an(r);if(!e)return null;let t=sn(e);return n===null?t:n.keys.has(e)?e:n.keys.has(t)?t:n.byArxivBase.get(t)??null}function Hs(r){let n=r.trim().split(/[\\/]/).filter(i=>i!==""&&i!=="."),e=-1;for(let i=0;i<n.length;i++){let s=n[i].toLowerCase();(s==="data"||s==="papers")&&(e=i)}if(e<0||e+1>=n.length)return null;let t=e+1;for(;t+1<n.length&&/^(?:processed|downloads)$/i.test(n[t]);)t++;let o=n[t];if(/^10\.\d{4,9}$/.test(o)&&t+2<n.length){let i=t+1;for(;i+1<n.length&&!Vp.test(n[i]);)i++;if(i>t+1)return n.slice(t,i).join("/")}if(t+2<n.length&&/^[a-z-]+(?:\.[a-z-]+)?$/i.test(o)&&/^\d{7}(?:v\d+)?$/i.test(n[t+1]))return`${o}/${n[t+1]}`;let a=t+1===n.length?o.replace(/(?:\.parsed)?\.[a-z0-9]{2,5}$/i,"").replace(/_(?:read|fulltext)$/i,""):o;return nn(a)}function Us(r){let n=new Set;for(let e of r.split(/\r?\n/)){let t=e.trim();t!==""&&!t.startsWith("#")&&n.add(t)}return[...n]}var Ws=/^((?:\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z-]+)?\/\d{7})(?:v\d+)?)$/i;function Bp(r){let n=on(r);if(n.startsWith("10."))return`https://doi.org/${n}`;if(/^pmc\d+$/i.test(n))return`https://www.ncbi.nlm.nih.gov/pmc/articles/${n.toUpperCase()}/`;if(/^\d{4,10}$/.test(n))return`https://pubmed.ncbi.nlm.nih.gov/${n}/`;let e=Ws.exec(n);return e!==null?`https://arxiv.org/abs/${e[1]}`:n.startsWith("http://")||n.startsWith("https://")?n:null}function Up(r){let n=on(r);return n.startsWith("10.")?"DOI":/^pmc\d+$/i.test(n)?"PMC":/^\d{4,10}$/.test(n)?"PMID":Ws.test(n)?"ARXIV":n.startsWith("http://")||n.startsWith("https://")?"URL":dr(n)||/\.[a-z0-9]{2,4}$/i.test(n)?"FILE":"ID"}function Bs(r){for(let n of r)if(n.paperId)return n.paperId;for(let n of r){let e=n.sourceFile??n.pdfFile,t=e?Hs(e):null;if(t)return t}return null}function ln(r,n){let e=new Map,t=(s,l)=>{let c=nn(s.trim()),d=an(c),u=l?sn(d):d,h=e.get(u);return h||(h={id:c,recordCount:0,sourceFiles:new Set,pdfFiles:new Set},e.set(u,h)),h};for(let s of r){let l=s.trim();l!==""&&t(l,!1)}if(e.size===0)for(let s of n){let l=Bs(s.sources);l&&t(l,!0)}if(e.size===0)return{papers:[],unmatchedPaperRecords:0};let o=Vs(e.keys()),a=0;for(let s of n){let l=Bs(s.sources);if(!l){a++;continue}let c=zs(l,o),d=c!==null?e.get(c):void 0;if(!d){let u=l.toLowerCase();for(let h of e.values()){let m=h.id.toLowerCase();if(m.endsWith(`/${u}`)||u.endsWith(`/${m}`)){d=h;break}}}if(!d){a++;continue}d.recordCount++;for(let u of s.sources)u.sourceFile&&d.sourceFiles.add(u.sourceFile),u.pdfFile&&d.pdfFiles.add(u.pdfFile)}return{papers:Array.from(e.values(),s=>({id:s.id,badge:Up(s.id),url:Bp(s.id),recordCount:s.recordCount,sourceFiles:[...s.sourceFiles],pdfFiles:[...s.pdfFiles]})),unmatchedPaperRecords:a}}function qs(r,n){return!r||n>0?null:r===Ns?"The pipeline finished with INSUFFICIENT_SOURCE_DOCUMENTS (no source papers matched the criteria, so 0 records were produced).":r==="completed"?"The pipeline finished with 0 matching records.":`The pipeline finished with status "${r}" and 0 records.`}function Wp(r,n,e,t,o){let a=e.status==="running",i=a||o&&bo(e),s={records:[],resultStatus:null};if(r.error){if(r.error.status===404&&!t&&(a||e.status==="error"&&e.message))return{...s,error:null};let c=r.error.message||"network error";return{...s,error:{message:`Could not load data file "${n}": ${c}`,cause:c,errorType:r.error.errorType,field:"dataFile",recoverable:!0,...i?{transient:!0}:{}}}}let l=Os(r.data,n);return l.error?{...s,error:{message:l.error,cause:"not a JSON list",errorType:"validation",field:"dataFile",recoverable:!0,...i?{transient:!0}:{}}}:{records:l.records,resultStatus:l.resultStatus,error:null}}var qp=500;function Gp(r,n){if(n.length===0)return!0;let e=new Set(r.map(t=>t.path));return n.slice(0,qp).some(t=>Object.keys(t).some(o=>e.has(o)))}async function Gs(r,n,e,t=!1,o=!1){let a=f=>f?r.json(f):Promise.resolve({data:null}),i=f=>f?r.text(f):Promise.resolve(null),[s,l,c]=await Promise.all([a(e),a(n.schemaFile),i(n.inputsFile)]),{records:d,resultStatus:u,error:h}=e?Wp(s,e,n,t,o):{records:[],resultStatus:null,error:null};n.schemaFile&&l.error&&console.warn(`[CuratedDatasetViewer] Could not load schema file "${n.schemaFile}": ${l.error.message}`),n.inputsFile&&c===null&&console.warn(`[CuratedDatasetViewer] Could not load inputs file "${n.inputsFile}".`);let m=l.data,g=v(m)?ua(m):null;return{activeDataFile:e,records:d,resultStatus:u,fields:g&&Gp(g,d)?g:pa(d),inputs:c!==null?Us(c):[],error:h}}var cn=32767,Ks="curated_dataset_export";function Kp(r,n){let e=R(r,n.id);return $(e)?"":typeof e=="number"||typeof e=="boolean"?e:typeof e=="object"?JSON.stringify(e):String(e)}function jp(r,n){let e=n.map(o=>o.pathLabel),t=r.map(o=>n.map(a=>Kp(o.record,a)));return[e,...t]}function Jp(r){let n=typeof r=="string"?r:r==null?"":String(r);return/[",\n\r]/.test(n)?`"${n.replace(/"/g,'""')}"`:n}function Xp(r){return`\uFEFF${r.map(e=>e.map(Jp).join(",")).join(`
`)}`}function Yp(r,n){let e=0,t=n.map(i=>i.map(s=>typeof s=="string"&&s.length>cn?(e++,s.slice(0,cn)):s)),o=r.utils.aoa_to_sheet(t),a=r.utils.book_new();return r.utils.book_append_sheet(a,o,"Data"),{base64:r.write(a,{bookType:"xlsx",type:"base64"}),truncatedCells:e}}function Qp(r){return r&&(r.split(/[\\/]/).pop()??"").replace(/\.[^.]+$/,"").replace(/[^A-Za-z0-9_-]+/g,"_").replace(/^-+/,"")||Ks}async function js(r){let n=jp(r.rows,r.columns),e=Qp(r.activeDataFile),t,o=0;if(r.format==="xlsx"){let i=await qr().catch(()=>{throw new Error("Could not load the Excel library, try again")}),s=Yp(i,n);t={filename:`${e}.xlsx`,content:s.base64,encoding:"base64"},o=s.truncatedCells}else t={filename:`${e}.csv`,content:Xp(n),encoding:"utf8"};return{...await r.fileAccess.saveExport(t),truncatedCells:o}}import{css as Zp}from"lit";var dn=Zp`
  .empty {
    color: var(--agys-ink-soft);
  }

  .badge {
    display: inline-block;
    max-width: 100%;
    padding: 1px 8px;
    border-radius: var(--cdv-radius-pill);
    background: var(--agys-control);
    color: var(--agys-ink);
    font-size: 11px;
    font-weight: 500;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    vertical-align: middle;
  }

  .bool.yes {
    color: var(--agys-ok);
    font-weight: 600;
  }

  .bool.no {
    color: var(--agys-bad);
    font-weight: 600;
  }

  .num {
    font-variant-numeric: tabular-nums;
  }

  .count {
    color: var(--agys-ink-soft);
    font-variant-numeric: tabular-nums;
  }
`;var zo=We((r,n,e,t)=>{let o=new Set(e);return r.groups.every(a=>o.has(a.id))&&n.every(a=>!ee(a)||!!t[Oe(a)])});function Js(r){let n={};for(let e of r.rows)ee(e)&&(n[Oe(e)]=!0);return{view:{expandedGroups:r.columns.groups.map(e=>e.id)},session:{expanded:n}}}function Xs(){return{view:{expandedGroups:[]},session:{expanded:{}}}}function Ys(r,n){return{view:{expandedGroups:r.includes(n)?r.filter(t=>t!==n):[...r,n]}}}function Qs(r,n){let e={...r};return e[n]?delete e[n]:e[n]=!0,{session:{expanded:e}}}function un(r,n,e){let t=r.find(o=>o.id===n);return e?t?t.desc?r.filter(o=>o.id!==n):r.map(o=>o.id===n?{id:n,desc:!0}:o):[...r,{id:n,desc:!1}]:t?t.desc?[]:[{id:n,desc:!0}]:[{id:n,desc:!1}]}import{html as W,nothing as Rt}from"lit";import{ref as mh}from"lit/directives/ref.js";import{styleMap as fh}from"lit/directives/style-map.js";import{consume as ih}from"@lit/context";import{css as sh,html as Ho,LitElement as lh,nothing as ch}from"lit";import{customElement as dh,property as uh,state as ph}from"lit/decorators.js";import{css as eh,html as kt,LitElement as th,nothing as Zs}from"lit";import{customElement as rh,property as Je}from"lit/decorators.js";import{ifDefined as nh}from"lit/directives/if-defined.js";import{repeat as oh}from"lit/directives/repeat.js";function ah(r,n){let e=new Set;return n.trim()===""||r.forEach((t,o)=>{Ia(t,n)&&e.add(o)}),e}var J=class extends th{constructor(){super(...arguments);this.sortKey="";this.arrayPath="";this.label="";this.columns=[];this.items=[];this.sorting=[];this.searchQuery="";this.rows=[];this.hitIndices=new Set}willUpdate(e){(e.has("items")||e.has("sorting")||e.has("columns"))&&(this.rows=_a(this.items,this.sorting,this.columns)),(e.has("items")||e.has("searchQuery"))&&(this.hitIndices=ah(this.items,this.searchQuery))}render(){let e=this.items.length,t=e===1?"1 item":`${e} items`;return kt`
      <table>
        <caption>
          <span class="title">${this.label}</span>
          <span class="count">${t}</span>
        </caption>
        <thead>
          <tr>
            ${this.columns.map(o=>this.renderHeader(o))}
          </tr>
        </thead>
        <tbody>
          ${oh(this.rows,o=>o.index,o=>this.renderRow(o))}
        </tbody>
      </table>
    `}renderHeader(e){let t=this.sorting.findIndex(i=>i.id===e.path),o=t>=0?this.sorting[t]:void 0,a=t===0?o?.desc?"descending":"ascending":void 0;return kt`
      <th
        scope="col"
        class=${e.type==="number"?"num":""}
        aria-sort=${nh(a)}>
        <button
          class="sort-button"
          data-path=${e.path}
          @click=${i=>{this.changeSort(e.path,i.shiftKey)}}>
          <span>${e.label}</span>
          ${o?kt`<agys-icon
                class="sort-icon"
                name=${o.desc?"arrow_downward":"arrow_upward"}
                size="sm"
              ></agys-icon>`:Zs}
          ${o&&this.sorting.length>1?kt`<span class="sort-index">${t+1}</span>`:Zs}
        </button>
      </th>
    `}renderRow(e){return kt`
      <tr
        class=${this.hitIndices.has(e.index)?"match":""}
        data-index=${String(e.index)}>
        ${this.columns.map(t=>this.renderCell(e,t))}
      </tr>
    `}renderCell(e,t){let o=R(e.item,t.path);return kt`
      <td class=${t.type==="number"?"num":""}>
        <span class="cell" data-path=${t.path} title=${T(o)}
          >${at(o,t.type)}</span
        >
      </td>
    `}changeSort(e,t){w(this,"sub-sort-change",{key:this.sortKey,sorting:un(this.sorting,e,t)})}};J.styles=[dn,eh`
      :host {
        display: block;
        padding: var(--agys-space-2) var(--agys-space-3);
        border-radius: var(--agys-radius-md);
        background: var(--agys-card);
        box-shadow: 0 0 0 1px var(--agys-card-edge);
        color: var(--agys-ink);
        font-size: 12px;
      }

      table {
        border-collapse: collapse;
        min-width: 240px;
      }

      caption {
        padding: 2px 0 6px;
        text-align: left;
        font-size: 12px;
        font-weight: 600;
        white-space: nowrap;
      }

      caption .count {
        display: inline-flex;
        align-items: center;
        height: 18px;
        margin-left: 6px;
        padding: 0 7px;
        border-radius: var(--cdv-radius-pill);
        background: var(--agys-control);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
      }

      th {
        padding: 0;
        text-align: left;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.02em;
        white-space: nowrap;
        background: var(--agys-sunken);
        color: var(--agys-ink-soft);
        border-bottom: 1px solid var(--agys-rule);
      }

      .sort-button {
        display: flex;
        align-items: center;
        gap: 2px;
        width: 100%;
        padding: 5px 10px;
        border: none;
        border-radius: var(--agys-radius-sm);
        background: none;
        color: inherit;
        font: inherit;
        cursor: pointer;
      }

      th.num .sort-button {
        justify-content: flex-end;
      }

      .sort-button:hover {
        color: var(--agys-ink);
        background: var(--agys-hover);
      }

      .sort-button:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: -2px;
      }

      .sort-icon {
        color: var(--agys-accent-ink);
      }

      .sort-index {
        font-size: 10px;
        font-weight: 600;
        color: var(--agys-accent-ink);
      }

      td {
        padding: 0;
        border-bottom: 1px solid var(--cdv-row-line);
        vertical-align: top;
      }

      tbody tr:last-child td {
        border-bottom: none;
      }

      .cell {
        display: block;
        max-width: 320px;
        padding: 5px 10px;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }

      td.num .cell {
        text-align: right;
        font-variant-numeric: tabular-nums;
      }

      tr.match td {
        background: var(--agys-accent-soft);
      }
    `],p([Je()],J.prototype,"sortKey",2),p([Je()],J.prototype,"arrayPath",2),p([Je()],J.prototype,"label",2),p([Je({attribute:!1})],J.prototype,"columns",2),p([Je({attribute:!1})],J.prototype,"items",2),p([Je({attribute:!1})],J.prototype,"sorting",2),p([Je()],J.prototype,"searchQuery",2),J=p([rh("curated-dataset-sub-table")],J);var hh=[],Xe=class extends lh{constructor(){super(...arguments);this.row=null;this.sections=[];this.sectionsRow=null}willUpdate(){let e=this.state?.data.columns??be;(this.row!==this.sectionsRow||e!==this.sectionsModel)&&(this.sectionsRow=this.row,this.sectionsModel=e,this.sections=this.row?Da(this.row,e):[])}render(){let e=this.row;if(!e)return ch;if(this.sections.length===0)return Ho`<p class="empty">No list fields in this record.</p>`;let t=this.state?.session.subSorting??{},o=this.state?.view.search??"";return Ho`
      <div class="sections">
        ${this.sections.map(a=>{let i=`${Oe(e)}:${a.path}`;return Ho`
            <curated-dataset-sub-table
              .sortKey=${i}
              .arrayPath=${a.path}
              .label=${a.title}
              .columns=${a.columns}
              .items=${a.items}
              .sorting=${t[i]??hh}
              .searchQuery=${o}></curated-dataset-sub-table>
          `})}
      </div>
    `}};Xe.styles=sh`
    :host {
      display: block;
      box-sizing: border-box;
      max-height: ${Jt}px;
      overflow: auto;
      padding: var(--agys-space-2) var(--agys-space-3) var(--agys-space-3);
      color: var(--agys-ink);
      font-family: var(--agys-font);
      font-size: 12px;
    }

    .sections {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: var(--agys-space-3);
    }

    .empty {
      margin: 0;
      padding: var(--agys-space-1) 0;
      color: var(--agys-ink-soft);
    }
  `,p([uh({attribute:!1})],Xe.prototype,"row",2),p([ih({context:G,subscribe:!0}),ph()],Xe.prototype,"state",2),Xe=p([dh("curated-dataset-row-detail")],Xe);function rl(r,n,e){let t=e.headerCount+n+1;if(r.kind==="detail")return W`
      <tr
        class="detail-row"
        role="row"
        data-index=${n}
        aria-rowindex=${t}
        ${mh(e.measureRow)}
      >
        <td class="detail-cell" colspan=${e.colCount}>
          <div class="detail-sticky">
            <curated-dataset-row-detail
              .row=${r.row.original}
            ></curated-dataset-row-detail>
          </div>
        </td>
      </tr>
    `;let o=r.row,a=e.expanded[o.id]===!0;return W`
    <tr
      class="record-row"
      role="row"
      data-index=${n}
      aria-rowindex=${t}
      aria-current=${o.original.index===e.sourceRecord?"true":Rt}
    >
      ${o.getVisibleCells().map(i=>yh(o,i,a,e))}
    </tr>
  `}var el="Source provenance is missing";function tl(r,n,e,t){return{enter:o=>{o.pointerType!=="touch"&&r.hoverSource(n,e,t,o.currentTarget)},leave:()=>{r.unhoverSource()}}}function gh(r){if(!r.quote)return Rt;let n=gr(r),e=n.length>0?` (${n.join(", ")})`:"";return`Source text: \u201C${r.quote}\u201D${e}`}function yh(r,n,e,t){let o=n.column,a=o.columnDef.meta,i=o.getIsPinned()==="start"?fh({left:`${t.pinnedLeft[o.id]??0}px`}):Rt,s=r.original,l=s.index+1;switch(a.role){case"index":return W`
        <td class="td-pinned td-index" style=${i}>${l}</td>
      `;case"expand":{if(!ee(s))return W`<td class="td-pinned td-expand" style=${i}></td>`;let c=e?"Collapse":"Expand";return W`
        <td class="td-pinned td-expand" style=${i}>
          <agys-button
            variant="ghost"
            icon-only
            leading-icon=${e?"expand_more":"chevron_right"}
            label="${c} row ${l} details"
            tooltip="${c} details"
            .expanded=${e}
            @click=${()=>{t.toggleRow(r.id)}}
          ></agys-button>
        </td>
      `}case"source":return s.sources.length===0&&s.fieldSources.size===0?W`
          <td class="td-pinned td-pinned-end td-source" style=${i}>
            <span
              class="source-missing"
              role="img"
              aria-label=${el}
              title=${el}
              ><agys-icon name="warning"></agys-icon></span
            >
          </td>
        `:W`
        <td class="td-pinned td-pinned-end td-source" style=${i}>
          <agys-button
            class="source-button"
            variant="ghost"
            icon-only
            leading-icon="description"
            label="Show the source of record ${l}"
            tooltip="Show record source"
            @click=${c=>{t.toggleSource(s,c.currentTarget)}}
          ></agys-button>
        </td>
      `;case"summary":{let c=a.node,d=n.getValue(),u=typeof d=="string"?d:"",h=u!==""&&Ra(s,c),m=h&&s.index===t.sourceRecord&&Ca(s,c,t.sourceField),g=u!==""&&s.fieldSources.size>0?Ta(s,c):[],f=g.length>0?tl(t,s.index,c.id,g):null;return W`
        <td
          class="td-summary"
          tabindex="0"
          role="button"
          aria-label="Expand ${c.label}"
          aria-current=${m?"true":Rt}
          title=${f?Rt:`Click to expand ${c.label}`}
          @pointerenter=${f?.enter}
          @pointerleave=${f?.leave}
          @click=${()=>{t.toggleGroup(c.id)}}
          @keydown=${b=>{(b.key==="Enter"||b.key===" ")&&(b.preventDefault(),t.toggleGroup(c.id))}}
        >
          ${h?W`
                <span class="cell-wrap">
                  <span class="cell-value">${u}</span>
                  <agys-icon
                    class="source-arrow"
                    name="open_in_full"
                    size="sm"
                  ></agys-icon>
                </span>
              `:u!==""?u:W`<span class="empty">—</span>`}
        </td>
      `}default:{let c=a.node,d=c.type==="number",u=R(s.record,c.id),h=T(u),m=h!==""?ke(s,c.id):void 0;if(!m)return W`
          <td class=${d?"num":""} role="gridcell" title=${h}>
            ${at(u,c.type)}
          </td>
        `;let g={label:c.pathLabel,valueText:h,source:m},{enter:f,leave:b}=tl(t,s.index,c.id,[g]),y=Ne(m,`Record ${l}`),x=gh(m);if(!y)return W`
          <td
            class=${d?"num":""}
            role="gridcell"
            aria-description=${x}
            @pointerenter=${f}
            @pointerleave=${b}
          >
            ${at(u,c.type)}
          </td>
        `;let N=P=>{w(P,"source-view",{...y,recordIndex:s.index,columnLabel:c.pathLabel,...h?{valueText:h}:{}})},k=s.index===t.sourceRecord&&m.field!==void 0&&m.field===t.sourceField;return W`
        <td
          class=${d?"td-cell-source num":"td-cell-source"}
          role="button"
          tabindex="0"
          aria-label="Show the source of ${c.pathLabel}: ${h}"
          aria-description=${x}
          aria-current=${k?"true":Rt}
          @pointerenter=${f}
          @pointerleave=${b}
          @click=${P=>{let ge=P.currentTarget;ge.ownerDocument.getSelection()?.toString()||N(ge)}}
          @keydown=${P=>{(P.key==="Enter"||P.key===" ")&&(P.preventDefault(),N(P.currentTarget))}}
        >
          <span class="cell-wrap">
            <span class="cell-value">${at(u,c.type)}</span>
            <agys-icon
              class="source-arrow"
              name="find_in_page"
              size="sm"
            ></agys-icon>
          </span>
        </td>
      `}}}import{css as vh}from"lit";var nl=vh`
  :host {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-height: 0;
    color: var(--agys-ink);
    font-family: var(--agys-font);
    font-size: 12px;
  }

  .table-wrap {
    flex: 0 1 auto;
    min-height: 0;
    margin: 0 var(--agys-space-3);
    overflow: auto;
    position: relative;
    background: var(--agys-card);
    border-radius: var(--agys-radius-lg);
    box-shadow: 0 0 0 1px var(--agys-card-edge);
  }

  /* Sits inside .table-wrap's scrollport so 100cqi on .detail-sticky excludes
     the vertical scrollbar. */
  .table-sizer {
    container-type: inline-size;
  }

  table {
    min-width: 100%;
    border-collapse: separate;
    border-spacing: 0;
    table-layout: fixed;
  }

  thead {
    position: sticky;
    top: 0;
    z-index: 3;
  }

  th {
    box-sizing: border-box;
    padding: 6px var(--agys-space-3);
    border-bottom: 1px solid var(--agys-rule);
    background-color: var(--agys-card);
    background-image: linear-gradient(var(--agys-sunken), var(--agys-sunken));
    color: var(--agys-ink-soft);
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.02em;
    text-align: left;
    vertical-align: middle;
    position: relative;
  }

  th:not(.th-row-end):not(.th-pinned-end)::after {
    content: '';
    position: absolute;
    top: 25%;
    bottom: 25%;
    right: 0;
    width: 1px;
    background: var(--agys-rule);
    pointer-events: none;
  }

  th.th-group {
    background-image: none;
  }

  th.th-pinned {
    position: sticky;
    z-index: 4;
  }

  th.th-pinned-end,
  td.td-pinned-end {
    box-shadow: inset -1px 0 0 var(--agys-rule);
  }

  td {
    box-sizing: border-box;
    height: ${No}px;
    padding: 6px var(--agys-space-3);
    border-bottom: 1px solid var(--cdv-row-line);
    background-color: var(--agys-card);
    color: var(--agys-ink);
    font-size: 12px;
    vertical-align: middle;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  th.num,
  td.num {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }

  tr.record-row:hover td {
    background-image: linear-gradient(var(--agys-hover), var(--agys-hover));
  }

  td.td-pinned {
    position: sticky;
    z-index: 2;
  }

  td.td-index {
    color: var(--agys-ink-soft);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }

  /* The record whose source the pane shows; the same look as the target row
     of the spreadsheet pane. */
  tr.record-row[aria-current] td {
    background-image: linear-gradient(
      var(--agys-accent-soft),
      var(--agys-accent-soft)
    );
  }

  tr.record-row[aria-current] td.td-index {
    color: var(--agys-accent-ink);
    font-weight: 600;
  }

  th.th-index,
  th.th-source {
    padding-left: var(--agys-space-2);
    padding-right: var(--agys-space-2);
  }

  th.th-source {
    text-align: center;
  }

  th.th-expand,
  td.td-expand,
  td.td-source {
    padding: 0;
    text-align: center;
  }

  .source-missing {
    color: var(--agys-warn);
  }

  td.td-summary {
    cursor: pointer;
  }

  /* A value with its own source. The cell itself is the control, so its text
     stays selectable. */
  td.td-cell-source {
    cursor: pointer;
  }

  /* Keeps the arrow in view when a long value is cut. */
  .cell-wrap {
    display: flex;
    align-items: center;
    gap: var(--agys-space-1);
    min-width: 0;
  }

  td.num .cell-wrap {
    justify-content: flex-end;
  }

  /* The td's ellipsis does not reach into a flex item, so cut here. */
  .cell-value {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* Clicks pass through the arrow to the cell. The icon font is
     user-select: none, and a click on such text keeps a selection made
     elsewhere, which the cell would take for a drag and ignore. */
  td.td-cell-source .source-arrow,
  td.td-summary .source-arrow {
    flex: none;
    margin-left: auto;
    color: var(--agys-ink-soft);
    pointer-events: none;
  }

  td.num.td-cell-source .source-arrow {
    margin-left: 0;
  }

  td.td-cell-source:hover .source-arrow,
  td.td-cell-source:focus-visible .source-arrow,
  td.td-summary:hover .source-arrow,
  td.td-summary:focus-visible .source-arrow {
    color: var(--agys-accent-ink);
  }

  /* Drawn inside the cell, so the next cell does not cover it. */
  td.td-cell-source:focus-visible,
  td.td-summary:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: -2px;
  }

  /* The cell whose own source the pane shows: a bar under the value, so it
     does not look like the focus ring above. */
  tr.record-row td[aria-current] {
    box-shadow: inset 0 -2px 0 var(--agys-accent);
  }

  tr.detail-row td.detail-cell {
    height: auto;
    padding: 0;
    background-color: var(--agys-sunken);
    white-space: normal;
    overflow: visible;
  }

  .detail-sticky {
    position: sticky;
    left: 0;
    width: 100cqi;
    box-sizing: border-box;
  }

  tr.spacer-row td {
    padding: 0;
    border: none;
    background-color: transparent;
  }

  .status-box {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--agys-space-2);
    padding: 48px 24px;
    color: var(--agys-ink-soft);
    text-align: center;
  }

  agys-alert:not([empty]) {
    margin: var(--agys-space-3) var(--agys-space-3) 0;
  }

  .note-banner {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--agys-space-2);
    margin: var(--agys-space-2) var(--agys-space-3) 0;
    padding: var(--agys-space-2) var(--agys-space-3);
    border-radius: var(--agys-radius-sm);
    background: var(--agys-warn-soft);
    color: var(--agys-warn-ink);
    font-size: 12px;
    font-weight: 500;
    line-height: 1.5;
  }

  .note-banner[data-empty] {
    margin: 0;
    padding: 0;
    height: 0;
    overflow: hidden;
  }

  .note-banner .note-text {
    flex: 1 1 200px;
    min-width: 0;
  }

  .note-banner .note-actions {
    display: flex;
    align-items: center;
    gap: var(--agys-space-2);
    margin-left: auto;
  }

  /* Match warning ink on --agys-warn-soft and let .note-actions space controls. */
  .note-banner agys-status::part(status) {
    padding: 0;
    color: var(--agys-warn-ink);
  }

  .skeleton-wrap {
    padding: var(--agys-space-4);
    display: flex;
    flex-direction: column;
    gap: var(--agys-space-2);
  }

  .skeleton-row {
    height: 32px;
    border-radius: var(--agys-radius-sm);
    background: var(--agys-sunken);
  }
`;import{html as Ct}from"lit";import{styleMap as ol}from"lit/directives/style-map.js";import{css as bh,html as Ye,LitElement as wh,nothing as pn}from"lit";import{customElement as xh,property as X,state as Sh}from"lit/decorators.js";var Bo="text/x-curated-dataset-column",Qt=null,hn=null,M=class extends wh{constructor(){super(...arguments);this.columnId="";this.label="";this.kind="leaf";this.moveId="";this.dragGroup="root";this.sortable=!1;this.sortDirection=null;this.sortIndex=null;this.filterable=!1;this.filterActive=!1;this.collapsed=!1;this.numeric=!1;this.dropSide=null;this.onSortClick=e=>{w(this,"sort-toggle",{columnId:this.columnId,multi:e.shiftKey})};this.onFilterClick=e=>{let t=e.currentTarget;w(this,"filter-open",{columnId:this.columnId,anchor:t.getBoundingClientRect()})};this.onChevronClick=()=>{let e=this.moveId||(vr(this.columnId)??this.columnId);w(this,"group-toggle",{groupId:e})};this.onDragStart=e=>{!this.moveId||!e.dataTransfer||(e.dataTransfer.setData(Bo,this.moveId),e.dataTransfer.effectAllowed="move",Qt=this.moveId,hn=this.dragGroup)};this.onDragOver=e=>{this.acceptsDrag(e)&&(e.preventDefault(),e.dataTransfer&&(e.dataTransfer.dropEffect="move"),this.dropSide=this.sideOf(e))};this.onDragLeave=e=>{let t=e.currentTarget,o=e.relatedTarget;o instanceof Node&&t.contains(o)||(this.dropSide=null)};this.onDrop=e=>{if(this.dropSide=null,!this.acceptsDrag(e))return;e.preventDefault();let t=e.dataTransfer?.getData(Bo)||Qt;Qt=null,hn=null,!(!t||t===this.moveId)&&w(this,"column-move",{sourceId:t,targetId:this.moveId,side:this.sideOf(e)})};this.onDragEnd=()=>{Qt=null,hn=null,this.dropSide=null}}acceptsDrag(e){return this.moveId!==""&&this.dragGroup!==""&&Qt!==this.moveId&&hn===this.dragGroup&&(e.dataTransfer?.types.includes(Bo)??!1)}sideOf(e){let t=this.getBoundingClientRect();return e.clientX<t.left+t.width/2?"before":"after"}render(){let e=["cell",this.numeric?"numeric":"",this.dropSide?`drop-${this.dropSide}`:""].filter(Boolean).join(" ");return Ye`
      <div
        class=${e}
        draggable=${this.moveId?"true":"false"}
        @dragstart=${this.onDragStart}
        @dragenter=${this.onDragOver}
        @dragover=${this.onDragOver}
        @dragleave=${this.onDragLeave}
        @drop=${this.onDrop}
        @dragend=${this.onDragEnd}
      >
        ${this.kind==="leaf"?pn:this.renderChevron()}
        ${this.sortable?this.renderSortButton():Ye`<span class="label">${this.label}</span>`}
        ${this.filterable?this.renderFilterButton():pn}
      </div>
    `}renderChevron(){let e=this.collapsed?"Expand":"Collapse";return Ye`
      <agys-button
        class="chevron"
        variant="ghost"
        icon-only
        leading-icon=${this.collapsed?"chevron_right":"expand_more"}
        label="${e} ${this.label}"
        tooltip="${e} ${this.label}"
        .expanded=${!this.collapsed}
        @click=${this.onChevronClick}
      ></agys-button>
    `}renderSortButton(){let e=this.sortDirection,t=`Sort by ${this.label}`;return e&&(t=`${this.label}, sorted ${e==="asc"?"ascending":"descending"}`,this.sortIndex!==null&&(t+=`, priority ${this.sortIndex}`)),Ye`
      <button
        class="label-button"
        aria-label=${t}
        title="Shift-click to sort by more than one column"
        @click=${this.onSortClick}
      >
        <span class="label">${this.label}</span>
        ${e?Ye`
              <span class="sort" aria-hidden="true">
                <agys-icon
                  name=${e==="asc"?"arrow_upward":"arrow_downward"}
                  size="sm"
                ></agys-icon>
                ${this.sortIndex===null?pn:Ye`<span class="sort-index">${this.sortIndex}</span>`}
              </span>
            `:pn}
      </button>
    `}renderFilterButton(){let e=this.filterActive?`Change the ${this.label} filter`:`Filter ${this.label}`;return Ye`
      <agys-button
        class=${this.filterActive?"filter-button active":"filter-button"}
        variant="ghost"
        icon-only
        leading-icon="filter_list"
        label=${e}
        tooltip=${e}
        haspopup="dialog"
        @click=${this.onFilterClick}
      ></agys-button>
    `}};M.styles=[bh`
      :host {
        display: flex;
        min-width: 0;
      }

      .cell {
        display: flex;
        flex: 1;
        align-items: center;
        gap: 2px;
        min-width: 0;
        user-select: none;
      }

      .cell.numeric {
        justify-content: flex-end;
      }

      .cell[draggable='true'] {
        cursor: grab;
      }

      .cell.drop-before {
        box-shadow: inset 2px 0 0 var(--agys-accent);
      }

      .cell.drop-after {
        box-shadow: inset -2px 0 0 var(--agys-accent);
      }

      .label-button {
        display: inline-flex;
        align-items: center;
        gap: 2px;
        min-width: 24px;
        min-height: 24px;
        padding: 0;
        border: none;
        background: none;
        color: inherit;
        font: inherit;
        text-align: inherit;
        cursor: pointer;
      }

      .label-button:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: 2px;
        border-radius: var(--agys-radius-sm);
      }

      .label {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .sort {
        display: inline-flex;
        align-items: center;
        padding: 0 3px;
        border-radius: var(--agys-radius-sm);
        background: var(--agys-accent-soft);
        color: var(--agys-accent-ink);
      }

      .sort-index {
        font-size: 10px;
        font-variant-numeric: tabular-nums;
      }

      .filter-button {
        flex-shrink: 0;
        margin-left: auto;
      }

      .cell.numeric .filter-button {
        margin-left: 0;
      }

      .filter-button.active {
        border-radius: var(--agys-radius-sm);
        background: var(--agys-accent-soft);
        --agys-ink-soft: var(--agys-accent-ink);
        --agys-ink: var(--agys-accent-ink);
      }

      .chevron {
        flex-shrink: 0;
      }
    `],p([X()],M.prototype,"columnId",2),p([X()],M.prototype,"label",2),p([X()],M.prototype,"kind",2),p([X()],M.prototype,"moveId",2),p([X()],M.prototype,"dragGroup",2),p([X({type:Boolean})],M.prototype,"sortable",2),p([X({attribute:!1})],M.prototype,"sortDirection",2),p([X({attribute:!1})],M.prototype,"sortIndex",2),p([X({type:Boolean})],M.prototype,"filterable",2),p([X({type:Boolean})],M.prototype,"filterActive",2),p([X({type:Boolean})],M.prototype,"collapsed",2),p([X({type:Boolean})],M.prototype,"numeric",2),p([Sh()],M.prototype,"dropSide",2),M=p([xh("curated-dataset-header-cell")],M);function il(r,n,e){return n.map((t,o)=>Ct`
      <tr role="row" aria-rowindex=${o+1}>
        ${t.map(a=>kh(r,a,e))}
      </tr>
    `)}function kh(r,n,e){let t=n.header.column,o=t.columnDef.meta.node?.parentId??"root",a=n.atEnd?" th-row-end":"";if(n.kind==="summary"){let g=Nt(t.id),f=r.getColumn(g)??t,b=f.getIsSorted()||null;return Ct`
      <th
        colspan=${n.colSpan}
        rowspan=${n.rowSpan}
        class="th-summary${a}"
        style=${ol({width:`${e.widths[g]??160}px`})}
      >
        <curated-dataset-header-cell
          .columnId=${g}
          .label=${t.columnDef.header}
          .kind=${"summary"}
          .moveId=${t.id}
          .dragGroup=${o}
          .sortable=${f.getCanSort()}
          .sortDirection=${b}
          .sortIndex=${al(f,b,e)}
          .collapsed=${!0}
        ></curated-dataset-header-cell>
      </th>
    `}if(n.kind==="group")return Ct`
      <th colspan=${n.colSpan} rowspan=${n.rowSpan} class="th-group${a}">
        <curated-dataset-header-cell
          .columnId=${t.id}
          .label=${t.columnDef.header}
          .kind=${"group"}
          .moveId=${t.id}
          .dragGroup=${o}
        ></curated-dataset-header-cell>
      </th>
    `;let i=t.getIsPinned()==="start",s=`${e.widths[t.id]??120}px`,l=ol(i?{width:s,left:`${e.pinnedLeft[t.id]??0}px`}:{width:s});if(t.id===Jn){let g=e.allExpanded?"Collapse all":"Expand all";return Ct`
      <th
        colspan=${n.colSpan}
        rowspan=${n.rowSpan}
        class="th-pinned th-expand"
        style=${l}
      >
        <agys-button
          variant="ghost"
          icon-only
          leading-icon=${e.allExpanded?"unfold_less":"unfold_more"}
          label=${g}
          tooltip=${g}
          @click=${f=>{w(f.currentTarget,"expand-all-toggle",null)}}
        ></agys-button>
      </th>
    `}if(t.id===Xn)return Ct`
      <th
        colspan=${n.colSpan}
        rowspan=${n.rowSpan}
        class="th-pinned th-pinned-end th-source"
        style=${l}
        aria-label="Source"
      >
        Source
      </th>
    `;let c=t.columnDef.meta.role==="leaf",d=t.columnDef.meta.node,u=c&&d?.kind==="leaf"&&d.type==="number",h=t.getIsSorted()||null,m=[i?"th-pinned th-index":"th-leaf",u?"num":"",n.atEnd?"th-row-end":""].filter(Boolean).join(" ");return Ct`
    <th
      colspan=${n.colSpan}
      rowspan=${n.rowSpan}
      class=${m}
      style=${l}
    >
      <curated-dataset-header-cell
        .columnId=${t.id}
        .label=${t.columnDef.header}
        .kind=${"leaf"}
        .numeric=${u}
        .moveId=${c?t.id:""}
        .dragGroup=${c?o:""}
        .sortable=${t.getCanSort()}
        .sortDirection=${h}
        .sortIndex=${al(t,h,e)}
        .filterable=${c}
        .filterActive=${t.getIsFiltered()}
      ></curated-dataset-header-cell>
    </th>
  `}function al(r,n,e){return n&&e.multiSort?r.getSortIndex()+1:null}var Rh=(r,n,e)=>Tr(r.original.searchText,e);function sl(r){return r.tableFeatures({rowSortingFeature:r.rowSortingFeature,columnFilteringFeature:r.columnFilteringFeature,globalFilteringFeature:r.globalFilteringFeature,columnFacetingFeature:r.columnFacetingFeature,rowExpandingFeature:r.rowExpandingFeature,columnVisibilityFeature:r.columnVisibilityFeature,columnPinningFeature:r.columnPinningFeature,columnOrderingFeature:r.columnOrderingFeature,rowPaginationFeature:r.rowPaginationFeature,sortedRowModel:r.createSortedRowModel(),filteredRowModel:r.createFilteredRowModel(),facetedRowModel:r.createFacetedRowModel(),facetedUniqueValues:r.createFacetedUniqueValues(),facetedMinMaxValues:r.createFacetedMinMaxValues(),expandedRowModel:r.createExpandedRowModel(),paginatedRowModel:r.createPaginatedRowModel(),sortFns:{alphanumeric:r.sortFn_alphanumeric,basic:r.sortFn_basic},filterFns:ho})}function ll(r,{data:n,view:e,session:t},o,a){return{features:r,data:n.rows,columns:o.columnDefs,getRowId:Oe,getRowCanExpand:i=>ee(i.original),globalFilterFn:Rh,getColumnCanGlobalFilter:i=>i.id===_t,autoResetPageIndex:!1,autoResetExpanded:!1,state:{sorting:e.sorting,columnFilters:e.columnFilters,globalFilter:e.search,columnOrder:o.columnOrder,columnVisibility:o.visibility,columnPinning:{start:o.pinnedIds,end:[]},expanded:t.expanded,pagination:{pageIndex:t.pageIndex,pageSize:xr(e.pageSize)}},onColumnFiltersChange:i=>{a(ni(i,e.columnFilters))}}}function cl(r,n,e){return new r.VirtualizerController(n,{...e,count:0,overscan:10,initialRect:{width:800,height:800}})}var Ch=500,dl=15,Th=["search","sorting","columnFilters","pageSize"],mn=class{constructor(){this.model={columnDefs:[],widths:{},pinnedIds:[],pinnedLeft:{},columnOrder:[],visibility:{},chips:[]};this.lastDisplayRows=[]}update(n){let e=this.lastState;if(n===e)return{model:this.model,dataChanged:!1,resetScroll:!1};this.lastState=n;let{data:t,view:o}=n,a=t.columns!==e?.data.columns,i=t.rows!==e?.data.rows,s=this.model;if(a){let c=ze(t.columns).map(d=>d.id);s={...s,columnDefs:ja(t.columns),pinnedIds:c}}if(a||i){let c=Eh(t.columns,t.rows);s={...s,widths:c,pinnedLeft:ks(s.pinnedIds,c)}}(a||o.columnOrder!==e?.view.columnOrder)&&(s={...s,columnOrder:Ds(t.columns,o)}),(a||o.hiddenColumns!==e?.view.hiddenColumns||o.expandedGroups!==e?.view.expandedGroups)&&(s={...s,visibility:Ga(t.columns,o)}),(a||o.columnFilters!==e?.view.columnFilters)&&(s={...s,chips:o.columnFilters.map(c=>({id:c.id,label:ci(c,t.columns)}))}),this.model=s;let l=e!==void 0&&(Th.some(c=>o[c]!==e.view[c])||n.session.pageIndex!==e.session.pageIndex);return{model:s,dataChanged:a||i,resetScroll:l}}displayRows(n,e){return(n!==this.lastPageRows||e!==this.lastExpanded)&&(this.lastPageRows=n,this.lastExpanded=e,this.lastDisplayRows=Rs(n,e)),this.lastDisplayRows}};function Eh(r,n){let e=n.slice(0,Ch),t=ze(r).map(i=>({id:i.id,role:i.meta.role,label:i.header,samples:i.meta.role==="index"?[String(Math.max(n.length,1))]:[]}));for(let i of r.leaves){let s=e.map(l=>T(R(l.record,i.id))).filter(l=>l!=="");t.push({id:i.id,role:"leaf",label:i.label,samples:s})}for(let i of r.groups){let s=e.map(l=>_e(l.record,i)).filter(l=>l!=="");t.push({id:i.summaryId,role:"summary",label:i.label,samples:s})}let o=Ss(t),a=new Set;for(let i of r.leaves)e.some(s=>ke(s,i.id)!==void 0)&&(o[i.id]+=dl,a.add(i.id));for(let i of r.groups)Ve(i).some(s=>a.has(s.id))&&(o[i.summaryId]+=dl);return o}import{html as Zt,nothing as xl}from"lit";import{createRef as sm,ref as lm}from"lit/directives/ref.js";import{css as Mh,html as ul,LitElement as Ah}from"lit";import{customElement as Ih,property as Uo}from"lit/decorators.js";import{live as pl}from"lit/directives/live.js";import{repeat as Dh}from"lit/directives/repeat.js";import{styleMap as _h}from"lit/directives/style-map.js";import{html as Ph}from"lit";var $h=4,Ae=8;function Fh(r,n,e,t=$h){let o=Math.max(r.bottom+t,Ae),a=Math.max(e-r.top+t,Ae),i=Math.max(r.left,Ae),s=Math.max(n-r.right,Ae),l=Math.max(0,e-o-Ae),c=Math.max(0,e-a-Ae),d=Math.max(0,n-i-Ae),u=Math.max(0,n-s-Ae);return{...l>=c?{top:o,roomY:l}:{bottom:a,roomY:c},...d>=u?{left:i,roomX:d}:{right:s,roomX:u}}}var me=class{constructor(n,e=()=>{}){this.host=n;this.beforeClose=e;this.close=()=>{this.beforeClose(),w(this.host,"popover-close",null)};this.onPointerDown=n=>{let e=this.card();e&&!n.composedPath().includes(e)&&this.close()};this.onKeyDown=n=>{n.key==="Escape"&&this.close()};n.addController(this)}hostConnected(){this.host.ownerDocument.addEventListener("pointerdown",this.onPointerDown,!0),this.host.ownerDocument.addEventListener("keydown",this.onKeyDown)}hostDisconnected(){this.host.ownerDocument.removeEventListener("pointerdown",this.onPointerDown,!0),this.host.ownerDocument.removeEventListener("keydown",this.onKeyDown)}hostUpdated(){let n=this.card(),e=this.host.anchor,t=this.host.ownerDocument.defaultView;if(!n||!e||!t)return;let o=Fh(e,t.innerWidth,t.innerHeight,this.host.anchorGap),a=i=>i===void 0?"":`${Math.round(i)}px`;n.style.top=a(o.top),n.style.bottom=a(o.bottom),n.style.left=a(o.left),n.style.right=a(o.right),n.style.setProperty("--popover-room-x",a(o.roomX)),n.style.setProperty("--popover-room-y",a(o.roomY)),n.dataset.side=o.top===void 0?"above":"below",n.dataset.align=o.left===void 0?"right":"left"}card(){return this.host.renderRoot.querySelector(".popover-card")}};function Tt(r,n,e,t=r){return Ph`
    <div class="popover-card" role="dialog" aria-label=${t}>
      <div class="popover-title">
        <span class="title">${r}</span>
        <agys-button
          id="close-button"
          variant="ghost"
          icon-only
          leading-icon="close"
          label="Close"
          tooltip="Close"
          @click=${n}
        ></agys-button>
      </div>
      ${e}
    </div>
  `}import{css as Lh}from"lit";var Ie=Lh`
  :host {
    display: contents;
    --popover-room-x: calc(100vw - 16px);
    --popover-room-y: 360px;
  }

  .popover-card {
    position: fixed;
    z-index: 100;
    box-sizing: border-box;
    max-width: min(420px, var(--popover-room-x));
    max-height: min(480px, var(--popover-room-y));
    overflow: auto;
    padding: var(--agys-space-1);
    border: none;
    border-radius: var(--agys-radius-md);
    background: var(--agys-paper);
    box-shadow: var(--agys-lift-2);
    color: var(--agys-ink);
    font-family: var(--agys-font);
    font-size: 12px;
  }

  .popover-title {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--agys-space-2);
    height: var(--agys-control-h);
    padding: 0 var(--agys-space-2);
    margin: 0;
  }

  .popover-title .title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
    color: var(--agys-ink-soft);
  }

  .menu-item {
    display: flex;
    align-items: center;
    gap: var(--agys-space-2);
    box-sizing: border-box;
    min-height: var(--agys-control-h);
    padding: 0 var(--agys-space-2);
    border: none;
    border-radius: var(--agys-radius-sm);
    background: transparent;
    color: var(--agys-ink);
    font: 500 12px var(--agys-font);
    cursor: pointer;
    transition: background-color 0.12s ease;
  }

  .menu-item:hover:not(:disabled) {
    background: var(--agys-hover);
  }

  .menu-item:disabled {
    color: var(--agys-ink-faint);
    cursor: default;
  }

  .menu-item:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: -2px;
  }

  .popover-footer {
    display: flex;
    justify-content: flex-end;
    padding: var(--agys-space-1) var(--agys-space-2);
  }
`;var Nh=16;function hl(r,n){return r.flatMap((e,t)=>[{node:e,depth:n,previous:r[t-1],next:r[t+1]},...e.kind==="group"?hl(e.children,n+1):[]])}var De=class extends Ah{constructor(){super(...arguments);this.model=be;this.view=Te;this.anchor=null;this.movedFocus=null;this.dismiss=new me(this)}firstUpdated(){this.renderRoot.querySelector("input")?.focus({preventScroll:!0})}updated(e){this.movedFocus&&e.has("view")&&(this.focusMoveButton(this.movedFocus.id,this.movedFocus.direction),this.movedFocus=null)}setVisible(e,t){this.movedFocus=null,w(this,"column-visibility-change",{ids:e,visible:t}),this.requestUpdate()}move(e,t){let o=t==="up"?e.previous:e.next;o&&(this.movedFocus={id:e.node.id,direction:t},w(this,"column-move",{sourceId:e.node.id,targetId:o.id,side:t==="up"?"before":"after"}))}resetView(){this.movedFocus=null,w(this,"view-reset",null)}async focusMoveButton(e,t){let o=Array.from(this.renderRoot.querySelectorAll(".row")).find(s=>s.dataset.id===e),i=[t,t==="up"?"down":"up"].map(s=>o?.querySelector(`[data-move="${s}"]`)).find(s=>s&&!s.disabled);await i?.updateComplete,i?.focus()}render(){let e=new Set(this.view.hiddenColumns),t=hl(Yt(this.model,this.view.columnOrder),0);return Tt("Columns",this.dismiss.close,ul`
        <div class="tree">
          ${Dh(t,o=>o.node.id,o=>this.renderRow(o,e))}
        </div>
        <div class="popover-footer">
          <agys-button
            id="reset-view"
            @click=${()=>{this.resetView()}}
          >
            Reset view
          </agys-button>
        </div>
      `)}renderRow(e,t){let{node:o,depth:a}=e,i=o.kind==="group"?Ve(o).map(c=>c.id):[o.id],s=i.filter(c=>!t.has(c)).length,l=i.length>0&&s===i.length;return ul`
      <div
        class="menu-item row ${o.kind}"
        data-id=${o.id}
        style=${_h({paddingLeft:`${4+a*Nh}px`})}
      >
        <label class="toggle">
          <input
            type="checkbox"
            .checked=${pl(l)}
            .indeterminate=${pl(s>0&&!l)}
            @change=${c=>{if(o.kind==="group")this.setVisible(i,!l);else{let d=c.target;this.setVisible(i,d.checked)}}}
          />
          <span class="name" title=${o.label}>${o.label}</span>
        </label>
        <agys-button
          data-move="up"
          variant="ghost"
          icon-only
          leading-icon="arrow_upward"
          label="Move ${o.label} up"
          tooltip="Move up"
          ?disabled=${!e.previous}
          @click=${()=>{this.move(e,"up")}}
        ></agys-button>
        <agys-button
          data-move="down"
          variant="ghost"
          icon-only
          leading-icon="arrow_downward"
          label="Move ${o.label} down"
          tooltip="Move down"
          ?disabled=${!e.next}
          @click=${()=>{this.move(e,"down")}}
        ></agys-button>
      </div>
    `}};De.styles=[Ie,Mh`
      .popover-card {
        width: 300px;
      }

      .row {
        gap: 2px;
        padding-right: 0;
      }

      .toggle {
        display: flex;
        flex: 1;
        align-items: center;
        gap: 6px;
        min-width: 0;
        cursor: pointer;
      }

      .toggle input {
        margin: 0;
        accent-color: var(--agys-accent);
      }

      .name {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .group > .toggle .name {
        font-weight: 600;
      }
    `],p([Uo({attribute:!1})],De.prototype,"model",2),p([Uo({attribute:!1})],De.prototype,"view",2),p([Uo({attribute:!1})],De.prototype,"anchor",2),De=p([Ih("curated-dataset-column-menu")],De);import{css as Vh,html as Y,LitElement as zh,nothing as Qe}from"lit";import{customElement as Hh,property as vn,state as Wo}from"lit/decorators.js";async function fn(r){if(typeof navigator<"u"&&navigator.clipboard?.writeText)try{return await navigator.clipboard.writeText(r),!0}catch{}return Oh(r)}function Oh(r){if(typeof document>"u"||!document.body)return!1;let n=document.createElement("textarea");n.value=r,n.setAttribute("readonly",""),n.style.position="fixed",n.style.opacity="0",document.body.appendChild(n),n.select();try{return document.execCommand("copy")}catch{return!1}finally{n.remove()}}function gn(r=window){return r.parent!==void 0&&r.parent!==r&&typeof r.sidecar?.ui?.toggleAuxPane=="function"}function yn(r,n=window){let e=it(r),t;if(/^[A-Za-z]:\//.test(e)){let o=e.slice(0,2),a=e.slice(2).split("/").map(encodeURIComponent).join("/");t=`file:///${o}${a}`}else e.startsWith("//")?t=`file://${e.slice(2).split("/").map(encodeURIComponent).join("/")}`:t=`file://${e.split("/").map(encodeURIComponent).join("/")}`;n.sidecar?.ui?.toggleAuxPane?.({tabType:"fileView",uri:t})}var Bh=new Intl.NumberFormat("en-US");function ml(r){return`Saved to this conversation. Download it from Documents in the Overview panel${r!==null?", or copy its path":""}.`}function fl(r){return r===0?"":`${r===1?"1 cell":`${r} cells`} cut to Excel's ${Bh.format(cn)}-character limit; use CSV for the full text.`}var Q=class extends zh{constructor(){super(...arguments);this.rowCount=0;this.columnCount=0;this.anchor=null;this.runExport=async()=>{throw new Error("Export is not configured")};this.status={kind:"idle"};this.copied=null;this.politeStatus="";this.dismiss=new me(this)}firstUpdated(){this.renderRoot.querySelector(".export-option")?.focus()}disconnectedCallback(){super.disconnectedCallback(),clearTimeout(this.copiedTimer)}async choose(e){if(this.status.kind!=="saving"){clearTimeout(this.copiedTimer),this.copied=null,this.politeStatus="Saving\u2026",this.status={kind:"saving",format:e};try{let t=await this.runExport(e);if(!this.isConnected)return;let o=fl(t.truncatedCells),a=[...e==="xlsx"?[ml(t.path)]:[],...o?[o]:[]];this.politeStatus=a.length>0?`Saved ${t.filename}. ${a.join(" ")}`:`Saved ${t.filename}`,this.status={kind:"saved",format:e,...t}}catch(t){if(!this.isConnected)return;this.politeStatus="";let o=t instanceof Error?t.message:String(t);this.status={kind:"error",message:o}}}}async copy(e){let t=this.status,o=await fn(e);if(!this.isConnected||this.status!==t)return;let a=o?"Path copied":"Could not copy the path";this.copied={ok:o,message:a},this.politeStatus=o?a:"",clearTimeout(this.copiedTimer),this.copiedTimer=setTimeout(()=>{this.copied=null,this.politeStatus=""},1500)}renderOption(e,t,o){let a=this.status.kind==="saving"?this.status.format:null,i=a===e;return Y`
      <button
        id="export-${e}"
        class="menu-item export-option"
        ?disabled=${a!==null&&a!==e}
        aria-busy=${i?"true":Qe}
        aria-disabled=${i?"true":Qe}
        @click=${()=>{this.choose(e)}}
      >
        ${i?Y`<span class="spinner" aria-hidden="true"></span>`:Y`<agys-icon name=${t}></agys-icon>`}
        <span>${o}</span>
      </button>
    `}renderSaved(e){let{path:t}=e,o=t??e.filename,a=mt(o),i=e.format==="xlsx",s=t!==null&&gn()&&!i,l=this.copied,c=l?l.ok?"check":"error":"content_copy",d=fl(e.truncatedCells);return Y`
      <div class="saved-box">
        <div class="saved-header">
          <agys-icon class="saved-icon" name="check"></agys-icon>
          <span>Saved</span>
        </div>
        <div class="path-row">
          ${s?Y`<button
                class="link-button path"
                title=${o}
                @click=${()=>{yn(t)}}
              >${a}</button>`:Y`<span class="path" title=${o}>${a}</span>`}
          ${t===null?Qe:Y`
                <agys-button
                  id="copy-path"
                  class="copy"
                  variant=${l&&!l.ok?"danger":"ghost"}
                  icon-only
                  leading-icon=${c}
                  label="Copy path"
                  tooltip=${l?.message??"Copy path"}
                  @click=${()=>{this.copy(t)}}
                ></agys-button>
              `}
        </div>
        ${i?Y`<p class="saved-hint">${ml(t)}</p>`:Qe}
        ${d?Y`<p class="cut-note">${d}</p>`:Qe}
      </div>
    `}render(){let e=this.rowCount===1?"1 row":`${this.rowCount} rows`,t=this.columnCount===1?"1 column":`${this.columnCount} columns`,o=this.copied;return Tt("Export",this.dismiss.close,Y`
        <div class="options">
          ${this.renderOption("csv","description","CSV (.csv)")}
          ${this.renderOption("xlsx","table_view","Excel (.xlsx)")}
        </div>
        <p class="summary">
          ${e} · ${t} (all pages, visible columns)
        </p>
        ${this.status.kind==="saved"?this.renderSaved(this.status):Qe}
        <div role="alert">
          ${this.status.kind==="error"?Y`
                <p class="error">
                  Could not export: ${this.status.message}
                </p>
              `:o&&!o.ok?Y`<span class="sr-only">${o.message}</span>`:Qe}
        </div>
        <span class="sr-only" role="status">${this.politeStatus}</span>
      `)}};Q.styles=[dt,Ie,ht,pt,Vh`
      .popover-card {
        width: 320px;
      }

      .options {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-1);
      }

      .export-option {
        width: 100%;
        text-align: left;
      }

      .export-option agys-icon {
        color: var(--agys-ink-soft);
      }

      .export-option:disabled agys-icon {
        color: inherit;
      }

      .export-option[aria-disabled='true'] {
        cursor: default;
      }

      .export-option[aria-disabled='true']:hover {
        background: none;
      }

      .spinner {
        box-sizing: border-box;
        flex: none;
        width: 16px;
        height: 16px;
        border: 2px solid var(--agys-card-edge);
        border-top-color: var(--agys-accent);
        border-radius: 50%;
        animation: spin 0.75s linear infinite;
      }

      @media (prefers-reduced-motion: reduce) {
        .spinner {
          animation-duration: 3s;
        }
      }

      @keyframes spin {
        to {
          transform: rotate(360deg);
        }
      }

      .summary {
        margin: var(--agys-space-1) 0 0;
        padding: var(--agys-space-1) var(--agys-space-2);
        color: var(--agys-ink-soft);
        font-size: 10.5px;
        font-style: italic;
        line-height: 1.4;
      }

      .saved-box {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-1);
        margin: var(--agys-space-2);
        padding: var(--agys-space-2) var(--agys-space-3);
        border-radius: var(--agys-radius-md);
        background: var(--agys-card);
        box-shadow: 0 0 0 1px var(--agys-card-edge);
      }

      .saved-header {
        display: flex;
        align-items: center;
        gap: var(--agys-space-1);
        font-weight: 600;
      }

      .saved-header .saved-icon {
        color: var(--agys-ok);
      }

      .path-row {
        display: flex;
        align-items: center;
        gap: var(--agys-space-2);
        min-width: 0;
        white-space: nowrap;
      }

      .path {
        flex: 0 1 auto;
        min-width: 0;
        line-height: 24px;
      }

      .copy {
        flex: none;
      }

      .cut-note,
      .saved-hint {
        margin: 0;
        color: var(--agys-ink-soft);
        font-size: 11px;
        line-height: 1.4;
      }

      .error {
        margin: var(--agys-space-2) 0 0;
        padding: var(--agys-space-2);
        border-radius: var(--agys-radius-sm);
        background: var(--agys-bad-soft);
        color: var(--agys-bad-ink);
        font-size: 11px;
        line-height: 1.4;
      }
    `],p([vn({type:Number})],Q.prototype,"rowCount",2),p([vn({type:Number})],Q.prototype,"columnCount",2),p([vn({attribute:!1})],Q.prototype,"anchor",2),p([vn({attribute:!1})],Q.prototype,"runExport",2),p([Wo()],Q.prototype,"status",2),p([Wo()],Q.prototype,"copied",2),p([Wo()],Q.prototype,"politeStatus",2),Q=p([Hh("curated-dataset-export-menu")],Q);import{css as Wh,html as Ze,LitElement as qh,nothing as Gh}from"lit";import{customElement as Kh,property as et,state as jh}from"lit/decorators.js";import{live as qo}from"lit/directives/live.js";var Et=class{constructor(n,e){this.host=n;this.options=e;this.draft="";this.synced="";this.sendLater=vt(t=>{this.commit(t)},e.delayMs),n.addController(this)}hostDisconnected(){this.sendLater.cancel()}sync(n){n!==this.synced&&this.reset(n)}reset(n){this.sendLater.cancel(),this.synced=n,this.draft=n,this.host.requestUpdate()}input(n){this.draft=n,this.host.requestUpdate(),this.sendLater(n)}commit(n=this.draft){this.sendLater.cancel();let e=this.options.normalize?.(n)??n;e===this.synced&&!this.options.sendUnchanged||(this.synced=e,this.options.send(e))}cancel(){this.sendLater.cancel()}};import{css as Uh}from"lit";var Pt=Uh`
  .field {
    box-sizing: border-box;
    width: 100%;
    height: var(--agys-control-h);
    padding: 0 10px;
    border: none;
    border-radius: var(--agys-radius-md);
    background: var(--agys-sunken);
    color: var(--agys-ink);
    font-family: inherit;
    font-size: 12px;
    transition:
      background-color 0.15s ease,
      box-shadow 0.15s ease;
  }

  .field:hover {
    background: var(--agys-hover);
  }

  .field::placeholder {
    color: var(--agys-ink-soft);
    opacity: 1;
  }

  .field:focus {
    outline: 2px solid transparent;
    background: var(--agys-paper);
    box-shadow: 0 0 0 2px var(--agys-accent);
  }
`;var Jh=10,Xh=200,Yh=new Intl.NumberFormat("en-US");function Qh(r){let n=Array.isArray(r)?r:[];return new Set(n.filter(e=>typeof e=="string"))}function gl(r){return typeof r=="string"?r:""}function yl(r){let n=Array.isArray(r)?r:[];return n.length===2?[ve(n[0]),ve(n[1])]:[null,null]}function vl(r){return r?ve(r.valueAsNumber):null}var q=class extends qh{constructor(){super(...arguments);this.columnId="";this.label="";this.kind="values";this.facets=[];this.range=null;this.value=void 0;this.anchor=null;this.narrow="";this.focusPending=!1;this.text=new Et(this,{delayMs:Xh,normalize:e=>e.trim()===""?"":e,send:e=>{e===""?this.sendClear():this.sendChange(e)}});this.dismiss=new me(this,()=>{this.kind==="text"?this.text.commit():this.kind==="range"&&this.applyRange()});this.onClearFilter=()=>{this.text.reset(""),this.renderRoot.querySelectorAll(".range input").forEach(e=>{e.value=""}),this.sendClear()};this.onTextInput=e=>{this.text.input(e.target.value)};this.onTextKeyDown=e=>{e.key==="Enter"&&this.text.commit()};this.onRangeChange=()=>{this.applyRange()};this.onRangeKeyDown=e=>{e.key==="Enter"&&this.applyRange()}}willUpdate(e){if(e.has("columnId")||e.has("kind")){this.narrow="",this.text.reset(gl(this.value)),this.focusPending=!0;return}e.has("value")&&this.text.sync(gl(this.value))}updated(){this.focusPending&&(this.focusPending=!1,this.renderRoot.querySelector("input")?.focus({preventScroll:!0}))}sendChange(e){w(this,"filter-change",{columnId:this.columnId,value:e})}sendClear(){w(this,"filter-clear",{columnId:this.columnId})}select(e){let t=this.facets.map(([i])=>i),o=new Set(t),a=[...t.filter(i=>e.has(i)),...Array.from(e).filter(i=>!o.has(i))];a.length===0?this.sendClear():this.sendChange(a),this.requestUpdate()}valueRows(e){let t=new Set(this.facets.map(([a])=>a)),o=Array.from(e).filter(a=>!t.has(a)).map(a=>[a,0]);return[...this.facets,...o]}applyRange(){let e=vl(this.renderRoot.querySelector("#range-min")),t=vl(this.renderRoot.querySelector("#range-max")),[o,a]=yl(this.value);e===o&&t===a||(e===null&&t===null?this.sendClear():this.sendChange([e,t]))}render(){return Tt(this.label,this.dismiss.close,Ze`
        ${this.kind==="text"?this.renderText():this.kind==="range"?this.renderRange():this.renderValues()}
        <div class="popover-footer">
          <agys-button id="clear-filter" @click=${this.onClearFilter}>
            Clear filter
          </agys-button>
        </div>
      `,`Filter ${this.label}`)}renderValues(){let e=Qh(this.value),t=this.valueRows(e),o=this.narrow.trim().toLowerCase(),a=o?t.filter(([s])=>s.toLowerCase().includes(o)):t,i=a.map(([s])=>s);return Ze`
      ${t.length>Jh?Ze`
            <input
              id="narrow"
              class="field narrow"
              type="text"
              placeholder="Find a value"
              aria-label="Find a value"
              autocomplete="off"
              .value=${qo(this.narrow)}
              @input=${s=>{this.narrow=s.target.value}}
            />
          `:Gh}
      <div class="value-tools">
        <agys-button
          id="select-all"
          variant="ghost"
          ?disabled=${a.length===0}
          @click=${()=>{this.select(new Set([...e,...i]))}}
        >
          Select all
        </agys-button>
        <agys-button
          id="clear-values"
          variant="ghost"
          ?disabled=${!i.some(s=>e.has(s))}
          @click=${()=>{this.select(new Set([...e].filter(s=>!i.includes(s))))}}
        >
          Clear
        </agys-button>
      </div>
      <div class="values" role="group" aria-label="Values">
        ${a.length===0?Ze`<div class="no-values">No values</div>`:a.map(([s,l])=>Ze`
                <label class="menu-item value-row">
                  <input
                    type="checkbox"
                    .checked=${qo(e.has(s))}
                    @change=${c=>{let d=new Set(e);c.target.checked?d.add(s):d.delete(s),this.select(d)}}
                  />
                  <span class="value-text" title=${s}>${s}</span>
                  <span class="value-count">
                    ${Yh.format(l)}
                  </span>
                </label>
              `)}
      </div>
    `}renderText(){return Ze`
      <input
        id="text-filter"
        class="field"
        type="text"
        placeholder="Contains"
        aria-label="${this.label} contains"
        autocomplete="off"
        .value=${qo(this.text.draft)}
        @input=${this.onTextInput}
        @keydown=${this.onTextKeyDown}
      />
    `}renderRange(){let[e,t]=yl(this.value),o=this.range?String(this.range[0]):"Min",a=this.range?String(this.range[1]):"Max";return Ze`
      <div class="range">
        <input
          id="range-min"
          class="field"
          type="number"
          .step=${"any"}
          aria-label="Minimum"
          placeholder=${o}
          .value=${e===null?"":String(e)}
          @change=${this.onRangeChange}
          @keydown=${this.onRangeKeyDown}
        />
        <span aria-hidden="true">–</span>
        <input
          id="range-max"
          class="field"
          type="number"
          .step=${"any"}
          aria-label="Maximum"
          placeholder=${a}
          .value=${t===null?"":String(t)}
          @change=${this.onRangeChange}
          @keydown=${this.onRangeKeyDown}
        />
      </div>
    `}};q.styles=[Pt,Ie,Wh`
      .popover-card {
        width: 280px;
      }

      /* Column names can hold case-sensitive scientific terms (pH, mRNA, IC50). */
      .popover-title .title {
        letter-spacing: normal;
        text-transform: none;
      }

      .narrow {
        margin-bottom: 6px;
      }

      .value-tools {
        display: flex;
        gap: var(--agys-space-1);
        margin-bottom: var(--agys-space-1);
      }

      .values {
        max-height: 240px;
        overflow: auto;
      }

      .value-row {
        cursor: pointer;
      }

      .value-row input {
        margin: 0;
        accent-color: var(--agys-accent);
      }

      .value-text {
        flex: 1;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .value-count {
        font-family: var(--agys-font-mono);
        font-variant-numeric: tabular-nums;
        color: var(--agys-ink-soft);
      }

      .no-values {
        padding: 3px var(--agys-space-2);
        color: var(--agys-ink-soft);
      }

      .range {
        display: flex;
        align-items: center;
        gap: 6px;
      }

      .range .field {
        flex: 1;
        min-width: 0;
      }
    `],p([et()],q.prototype,"columnId",2),p([et()],q.prototype,"label",2),p([et()],q.prototype,"kind",2),p([et({attribute:!1})],q.prototype,"facets",2),p([et({attribute:!1})],q.prototype,"range",2),p([et({attribute:!1})],q.prototype,"value",2),p([et({attribute:!1})],q.prototype,"anchor",2),p([jh()],q.prototype,"narrow",2),q=p([Kh("curated-dataset-filter-popover")],q);import{consume as Zh}from"@lit/context";import{Task as em,TaskStatus as tm}from"@lit/task";import{css as rm,html as z,LitElement as nm,nothing as $t}from"lit";import{customElement as om,property as bn,state as bl}from"lit/decorators.js";function wl(r){return r.pdfFile??r.sourceFile}function am(r){let n=Math.max(r.lastIndexOf("/"),r.lastIndexOf("\\"));return n>=0&&n+1<r.length?r.slice(n+1):r}async function im(r,n){let e=[...new Set(r.map(o=>wl(o.source)).filter(o=>o!==null))],t=await Promise.all(e.map(o=>n.absolutePath(o).catch(()=>null)));return new Map(e.map((o,a)=>[o,t[a]]))}var ie=class extends nm{constructor(){super(...arguments);this.rowIndex=0;this.boxes=[];this.anchor=null;this.preview=!1;this.fileAccess=A;this.copied=null;this.dismiss=new me(this);this.paths=new em(this,{task:([e,t])=>im(e,t),args:()=>[this.boxes,this.fileAccess]})}get anchorGap(){return this.preview?-1:void 0}updated(e){e.has("boxes")&&!this.preview&&this.renderRoot.querySelector(".popover-card")?.focus({preventScroll:!0});for(let t of this.renderRoot.querySelectorAll("agys-button.copy")){let o=this.renderRoot.querySelector(`#${t.dataset.labelId}`);o&&t.describedBy[0]!==o&&(t.describedBy=[o])}}disconnectedCallback(){super.disconnectedCallback(),clearTimeout(this.copiedTimer)}async copy(e,t){let o=this.boxes,a=await this.paths.taskComplete.catch(()=>{});if(!this.isConnected||this.boxes!==o)return;let i=a?.get(t)??null,s=await fn(i??this.fileAccess.resolvePath(t));if(!this.isConnected||this.boxes!==o)return;let l=s?i?"Path copied":"Path copied; the file is not on this machine":"Could not copy the path";this.copied={box:e,ok:s,message:l},clearTimeout(this.copiedTimer),this.copiedTimer=setTimeout(()=>{this.copied=null},1500)}render(){if(this.boxes.length===0)return $t;let e=this.copied,t=this.preview&&this.boxes.length===1?`Source of ${this.boxes[0].label} in record ${this.rowIndex+1}`:`Sources of record ${this.rowIndex+1}`;return z`
      <div
        class=${this.preview?"popover-card preview":"popover-card"}
        role="dialog"
        tabindex="-1"
        aria-label=${t}
      >
        <ul class="boxes">
          ${this.boxes.map((o,a)=>this.renderBox(o,a))}
        </ul>
        <span class="sr-only" role="status"
          >${e?.ok?e.message:""}</span
        >
        <span class="sr-only" role="alert"
          >${e&&!e.ok?e.message:""}</span
        >
      </div>
    `}renderBox(e,t){let{label:o,valueText:a,source:i}=e,s=wl(i),l=gr(i),c=`box-label-${t}`;return z`
      <li class="box">
        <div class="line header-line">
          <span class="label" id=${c} title=${o}>${o}</span>
          ${l.length>0?z`
                <div class="tags">
                  ${l.map(d=>z`<span class="tag" title=${d}>${d}</span>`)}
                </div>
              `:$t}
        </div>
        ${a?z`
              <div class="line detail-line value-line">
                <span class="line-prefix">Value:</span>
                <span class="value-text" title=${a}>${a}</span>
              </div>
            `:$t}
        ${i.quote?z`
              <div class="line detail-line quote-line">
                <span class="line-prefix">Source text:</span>
                <span class="quote" title=${i.quote}
                  >“${i.quote}”</span
                >
              </div>
            `:$t}
        ${i.comment?z`
              <div class="comment" title=${i.comment}>
                ${i.comment}
              </div>
            `:$t}
        ${s?z`<div class="line footer-line">
              ${this.renderFile(e,s,c)}
            </div>`:$t}
      </li>
    `}renderFile(e,t,o){let a=this.fileAccess.displayPath(t),i=this.paths.status===tm.COMPLETE?this.paths.value?.get(t):void 0,s=i??this.fileAccess.resolvePath(t),l=this.copied?.box===e?this.copied:null,c=l?l.ok?"check":"error":"content_copy";return z`
      ${this.renderFileTarget(e,t,a,i,s,o)}
      <agys-button
        class="copy"
        data-label-id=${o}
        variant=${l&&!l.ok?"danger":"ghost"}
        icon-only
        leading-icon=${c}
        .label=${`Copy the path of ${a}`}
        .tooltip=${l?.message??`Copy path: ${s}`}
        @click=${()=>{this.copy(e,t)}}
      ></agys-button>
    `}renderFileTarget(e,t,o,a,i,s){let l=mt(o);if(a===null)return z`
        <span class="path missing" title="Source file not on this machine">
          ${l}<span class="sr-only">, not on this machine</span>
        </span>
      `;let{source:c}=e,d=am(o),u=`Show in ${d} (${e.label})`,h=Ne(c,`Record ${this.rowIndex+1}`);if(h){let m=c.pdfFile!==null&&c.pageNumber!==null?` at page ${c.pageNumber}`:"",g=c.quote?" and highlight the source text":"",f=`Open ${d}${m}${g}`;return z`
        <agys-button
          class="show-source"
          variant="ghost"
          leading-icon="find_in_page"
          .label=${u}
          .tooltip=${f}
          @click=${()=>{w(this,"source-view",{...h,recordIndex:this.rowIndex,...c.field!==void 0?{columnLabel:e.label}:{},...e.valueText?{valueText:e.valueText}:{}}),this.dismiss.close()}}
        >
          <span class="show-source-label">Show in ${d}</span>
        </agys-button>
      `}if(ha(t)){if(gn())return z`
          <agys-button
            class="show-source"
            variant="ghost"
            leading-icon="image"
            .label=${u}
            .tooltip=${`Open ${d}`}
            @click=${()=>{this.openImageInAntigravity(t,a)}}
          >
            <span class="show-source-label">Show in ${d}</span>
          </agys-button>
        `;let m=this.fileAccess.openUrl(t);if(m)return z`
          <a
            class="show-source"
            href=${m}
            target="_blank"
            rel="noopener noreferrer"
            aria-describedby=${s}
            title="Open ${d}"
          >
            <agys-icon name="image"></agys-icon>
            <span class="show-source-label">Show in ${d}</span>
          </a>
        `}return z`<span class="path" title=${i}>${l}</span>`}async openImageInAntigravity(e,t){let o=this.boxes,a=t??(await this.paths.taskComplete.catch(()=>{}))?.get(e)??null;!this.isConnected||this.boxes!==o||a&&(yn(a),this.dismiss.close())}};ie.styles=[Ie,ht,pt,rm`
      .popover-card {
        /* A set width lets line 1 and the tags end in an ellipsis. */
        width: min(420px, var(--popover-room-x));
      }

      /*
       * A preview's corner at its cell is square: a round one leaves a notch
       * where the pointer, on its way to the card, lands on the next row.
       */
      .popover-card.preview[data-side='below'][data-align='left'] {
        border-top-left-radius: 0;
      }

      .popover-card.preview[data-side='below'][data-align='right'] {
        border-top-right-radius: 0;
      }

      .popover-card.preview[data-side='above'][data-align='left'] {
        border-bottom-left-radius: 0;
      }

      .popover-card.preview[data-side='above'][data-align='right'] {
        border-bottom-right-radius: 0;
      }

      /* Focused on open so Tab starts here; show a ring only on keyboard focus. */
      .popover-card:focus {
        outline: none;
      }

      .popover-card:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: -2px;
      }

      .boxes {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-2);
        margin: 0;
        padding: 0;
        list-style: none;
      }

      /* Recessed inside the raised --agys-paper popover. */
      .box {
        display: flex;
        flex-direction: column;
        gap: var(--agys-space-1);
        padding: var(--agys-space-2);
        border-radius: var(--agys-radius-md);
        background: var(--agys-sunken);
      }

      .line {
        display: flex;
        align-items: center;
        gap: var(--agys-space-2);
        min-width: 0;
        white-space: nowrap;
      }

      .header-line {
        flex-wrap: wrap;
        align-items: flex-start;
        gap: var(--agys-space-1);
      }

      .label {
        flex: 1 1 8em;
        min-width: 6em;
        overflow: hidden;
        text-overflow: ellipsis;
        color: var(--agys-ink);
        font-weight: 600;
      }

      .tags {
        display: flex;
        flex-wrap: wrap;
        justify-content: flex-end;
        gap: var(--agys-space-1);
        margin-left: auto;
        flex: 0 1 auto;
        min-width: 0;
        max-width: 100%;
      }

      .tag {
        box-sizing: border-box;
        flex: 0 1 auto;
        min-width: 0;
        max-width: 100%;
        overflow: hidden;
        text-overflow: ellipsis;
        padding: 1px 8px;
        border-radius: var(--cdv-radius-pill);
        box-shadow: 0 0 0 1px var(--agys-card-edge);
        background: var(--agys-card);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font-mono);
        font-size: 11px;
        line-height: 18px;
      }

      .detail-line {
        gap: var(--agys-space-1);
        font-size: 12px;
        line-height: 1.4;
      }

      .line-prefix {
        flex: none;
        color: var(--agys-ink-soft);
        font-size: 11px;
      }

      .value-text,
      .quote {
        flex: 1;
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
      }

      .value-text {
        color: var(--agys-ink);
        font-weight: 500;
      }

      .quote {
        color: var(--agys-ink-soft);
        font-style: italic;
      }

      .comment {
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        color: var(--agys-ink-soft);
        font-size: 11.5px;
        line-height: 1.4;
        white-space: nowrap;
      }

      .footer-line {
        justify-content: space-between;
      }

      .show-source {
        flex: 0 1 auto;
        min-width: 0;
        max-width: 100%;
      }

      a.show-source {
        display: inline-flex;
        align-items: center;
        gap: var(--agys-space-1);
        box-sizing: border-box;
        height: var(--agys-control-h);
        padding: 0 var(--agys-space-3) 0 var(--agys-space-2);
        border-radius: var(--agys-radius-sm);
        background: transparent;
        color: var(--agys-ink-soft);
        font: 500 12px/1 var(--agys-font);
        text-decoration: none;
        white-space: nowrap;
        transition:
          background-color 0.15s ease,
          color 0.15s ease;
      }

      a.show-source:hover {
        background: var(--agys-hover);
        color: var(--agys-ink);
      }

      a.show-source:active {
        background: var(--agys-pressed);
      }

      a.show-source:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: 2px;
      }

      .show-source-label {
        min-width: 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .path {
        flex: 0 1 auto;
        min-width: 0;
        line-height: 24px;
      }

      .path.missing {
        color: var(--agys-ink-soft);
      }

      .copy {
        flex: none;
        margin-left: auto;
      }
    `],p([bn({type:Number})],ie.prototype,"rowIndex",2),p([bn({attribute:!1})],ie.prototype,"boxes",2),p([bn({attribute:!1})],ie.prototype,"anchor",2),p([bn({type:Boolean})],ie.prototype,"preview",2),p([Zh({context:_,subscribe:!0}),bl()],ie.prototype,"fileAccess",2),p([bl()],ie.prototype,"copied",2),ie=p([om("curated-dataset-source-popover")],ie);var cm=150,wn=class{constructor(n){this.host=n;this.active=null;this.opener=null;this.preview=null;this.previewRef=sm();this.cachedFacets=null;this.close=()=>{this.closePreview(),this.set(null)};this.hoverSource=(n,e,t,o)=>{if(clearTimeout(this.closeTimer),this.active||t.length===0)return;let a=this.preview;a?.rowIndex===n&&a.field===e||this.setPreview({rowIndex:n,field:e,boxes:t,cell:o,anchor:o.getBoundingClientRect()})};this.unhoverSource=()=>{clearTimeout(this.closeTimer),this.preview&&(this.closeTimer=setTimeout(this.closePreview,cm))};this.keepPreview=()=>{clearTimeout(this.closeTimer)};this.closePreview=()=>{clearTimeout(this.closeTimer),this.setPreview(null)};n.addController(this)}hostConnected(){}hostUpdated(){this.preview&&!this.preview.cell.isConnected&&this.closePreview()}hostDisconnected(){clearTimeout(this.closeTimer),this.preview=null}toggleColumns(n){this.set(this.active?.kind==="columns"?null:{kind:"columns",anchor:n})}toggleExport(n){this.set(this.active?.kind==="export"?null:{kind:"export",anchor:n})}toggleFilter(n,e){let t=this.active?.kind==="filter"&&this.active.columnId===n;this.set(t?null:{kind:"filter",columnId:n,anchor:e})}toggleSource(n,e,t){let o=Pa(n,t);if(o.length===0)return;let a=this.active?.kind==="source"&&this.active.rowIndex===n.index;this.opener=e,this.set(a?null:{kind:"source",rowIndex:n.index,boxes:o,anchor:e.getBoundingClientRect()})}render(n,e,t){let o=this.active;if(!o)return this.renderPreview();let{data:a,view:i}=e;if(o.kind==="columns")return Zt`
        <curated-dataset-column-menu
          .model=${a.columns}
          .view=${i}
          .anchor=${o.anchor}
          @column-visibility-change=${t.onColumnVisibilityChange}
          @column-move=${t.onColumnMove}
          @view-reset=${t.onViewReset}
          @popover-close=${this.close}
        ></curated-dataset-column-menu>
      `;if(o.kind==="export"){let s=rn(a.columns,i);return Zt`
        <curated-dataset-export-menu
          .rowCount=${e.session.visibleRecordCount}
          .columnCount=${s.length}
          .anchor=${o.anchor}
          .runExport=${t.runExport}
          @popover-close=${this.close}
        ></curated-dataset-export-menu>
      `}if(o.kind==="filter"){let s=a.columns.byId.get(o.columnId),l=n?.getColumn(o.columnId);return s?.kind!=="leaf"||!l?xl:Zt`
        <curated-dataset-filter-popover
          .columnId=${s.id}
          .label=${s.pathLabel}
          .kind=${s.filterKind}
          .facets=${s.filterKind==="values"?this.facetsFor(l,s):[]}
          .range=${s.filterKind==="range"?l.getFacetedMinMaxValues()??null:null}
          .value=${l.getFilterValue()}
          .anchor=${o.anchor}
          @filter-change=${t.onFilterChange}
          @filter-clear=${t.onFilterClear}
          @popover-close=${this.close}
        ></curated-dataset-filter-popover>
      `}return Zt`
      <curated-dataset-source-popover
        .rowIndex=${o.rowIndex}
        .boxes=${o.boxes}
        .anchor=${o.anchor}
        @popover-close=${this.close}
      ></curated-dataset-source-popover>
    `}renderPreview(){let n=this.preview;return n?Zt`
      <curated-dataset-source-popover
        ${lm(this.previewRef)}
        preview
        .rowIndex=${n.rowIndex}
        .boxes=${n.boxes}
        .anchor=${n.anchor}
        @pointerenter=${this.keepPreview}
        @pointerleave=${this.unhoverSource}
        @popover-close=${this.closePreview}
      ></curated-dataset-source-popover>
    `:xl}setPreview(n){if(n===this.preview)return;this.preview=n;let e=this.previewRef.value;if(n&&e?.isConnected){e.rowIndex=n.rowIndex,e.boxes=n.boxes,e.anchor=n.anchor;return}this.host.requestUpdate()}facetsFor(n,e){let t=n.getFacetedUniqueValues();if(this.cachedFacets?.leaf===e&&this.cachedFacets.map===t)return this.cachedFacets.facets;let o=dm(t,e);return this.cachedFacets={leaf:e,map:t,facets:o},o}set(n){n!==this.active&&(n&&this.closePreview(),this.active?.kind==="source"&&n?.kind!=="source"&&this.opener?.getRootNode()?.activeElement?.localName==="curated-dataset-source-popover"&&this.opener?.isConnected&&this.opener.focus({preventScroll:!0}),this.active=n,this.host.requestUpdate())}};function dm(r,n){let e=new Map;for(let[o,a]of r.entries()){let i=uo(o);i!==null&&e.set(i,(e.get(i)??0)+a)}for(let o of n.enumValues??[])e.has(o)||e.set(o,0);let t=Array.from(e.entries());return t.sort((o,a)=>a[1]-o[1]||qn(o[0],a[0])),t}import{customElement as um,property as pm}from"lit/decorators";var hm=3e3,Ft=class extends L{constructor(){super(...arguments);this.message="";this.timer=null}disconnectedCallback(){super.disconnectedCallback(),this.timer!==null&&this.clear()}show(e,{busy:t=!1}={}){this.cancelTimer(),this.message=e,!(!e||t)&&(this.timer=setTimeout(()=>{this.timer=null,this.message===e&&(this.message="")},hm))}clear(){this.cancelTimer(),this.message=""}cancelTimer(){this.timer!==null&&(clearTimeout(this.timer),this.timer=null)}render(){return E`<div class="status" role="status" part="status" title=${this.message||D}>${this.message}</div>`}};Ft.styles=I`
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
  `,p([pm({type:String})],Ft.prototype,"message",2),Ft=p([um("agys-status")],Ft);import{css as mm,html as Lt,LitElement as fm,nothing as gm}from"lit";import{customElement as ym,property as xn}from"lit/decorators.js";import{live as vm}from"lit/directives/live.js";var bm=new Intl.NumberFormat("en-US");function Sn(r){return bm.format(r)}function Sl(r){return`${Sn(r)} ${r===1?"row":"rows"}`}var Se=class extends fm{constructor(){super(...arguments);this.pageIndex=0;this.pageCount=1;this.pageSize="all";this.totalRows=0;this.onSizeChange=e=>{let t=e.target.value,o=Ot.find(a=>String(a)===t);o!==void 0&&w(this,"page-size-change",{pageSize:o}),this.requestUpdate()}}render(){return Lt`
      <label class="size">
        Rows per page
        <select id="page-size" class="field" @change=${this.onSizeChange}>
          ${Ot.map(e=>Lt`
              <option
                value=${String(e)}
                .selected=${vm(e===this.pageSize)}
              >
                ${e==="all"?"All":e}
              </option>
            `)}
        </select>
      </label>
      ${this.pageSize==="all"?Lt`<span class="range">${Sl(this.totalRows)}</span>`:this.renderPages()}
    `}renderPages(){let e=xr(this.pageSize),t=this.totalRows,o=Math.max(0,this.pageCount-1),a=Math.min(Math.max(0,this.pageIndex),o),i=Sn(Math.min(a*e+1,t)),s=Sn(Math.min((a+1)*e,t)),l=t===0?Sl(0):`Rows ${i}\u2013${s} of ${Sn(t)}`;return Lt`
      <span class="range">${l}</span>
      ${this.pageCount>1?this.renderNav(a,o):gm}
    `}renderNav(e,t){let o=(a,i,s,l)=>Lt`
      <agys-button
        id=${a}
        variant="ghost"
        icon-only
        leading-icon=${i}
        label=${s}
        tooltip=${s}
        ?disabled=${l<0||l>t||l===e}
        @click=${()=>{w(this,"page-change",{pageIndex:l})}}
      ></agys-button>
    `;return Lt`
      <div class="nav" role="group" aria-label="Pages">
        ${o("first-page","first_page","First page",0)}
        ${o("prev-page","chevron_left","Previous page",e-1)}
        ${o("next-page","chevron_right","Next page",e+1)}
        ${o("last-page","last_page","Last page",t)}
      </div>
    `}};Se.styles=[Pt,mm`
      :host {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        flex-wrap: wrap;
        gap: var(--agys-space-3);
        padding: 6px var(--agys-space-3) var(--agys-space-2);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font);
        font-size: 12px;
      }

      .size {
        display: inline-flex;
        align-items: center;
        gap: 6px;
      }

      select.field {
        width: auto;
        padding: 0 var(--agys-space-2);
        cursor: pointer;
      }

      .range {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-variant-numeric: tabular-nums;
      }

      .nav {
        display: inline-flex;
        gap: 2px;
      }
    `],p([xn({type:Number})],Se.prototype,"pageIndex",2),p([xn({type:Number})],Se.prototype,"pageCount",2),p([xn({attribute:!1})],Se.prototype,"pageSize",2),p([xn({type:Number})],Se.prototype,"totalRows",2),Se=p([ym("curated-dataset-pagination")],Se);import{css as xm,html as er,LitElement as Sm,nothing as Rl}from"lit";import{customElement as km,property as Mt}from"lit/decorators.js";import{live as Cl}from"lit/directives/live.js";import{css as wm}from"lit";var kl=wm`
  .badge-bar {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
  }

  .pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    box-sizing: border-box;
    height: 24px;
    padding: 0 10px;
    border: none;
    border-radius: var(--cdv-radius-pill);
    background: var(--agys-raised);
    color: var(--agys-ink);
    font-family: inherit;
    font-size: 11px;
    font-weight: 500;
    line-height: 1;
    white-space: nowrap;
    cursor: pointer;
    box-shadow: inset 0 0 0 1px var(--agys-card-edge-hover);
    transition:
      background-color 0.12s ease,
      box-shadow 0.12s ease;
  }

  .pill:hover {
    background: var(--agys-control);
  }

  .pill.active {
    font-weight: 600;
    box-shadow: inset 0 0 0 1.5px
      color-mix(in srgb, var(--agys-ink) 62%, transparent);
  }

  .pill:focus-visible {
    outline: 2px solid var(--agys-accent);
    outline-offset: 2px;
  }

  .pill-count {
    font-family: var(--agys-font-mono);
    font-size: 10.5px;
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--agys-ink-soft);
  }

  .pill.active .pill-count {
    color: var(--agys-ink);
  }

  .pill-text {
    max-width: 160px;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .pill.removable {
    padding-right: 0;
    gap: 2px;
    cursor: default;
  }

  .pill.removable:hover {
    background: var(--agys-raised);
  }

  .pill-remove {
    border-radius: var(--cdv-radius-pill);
  }

  .pill .pill-remove:hover {
    background: var(--agys-control);
    color: var(--agys-ink);
  }

  .pill-remove:focus-visible {
    outline-offset: 1px;
  }
`;var Rm=560,Cm=150,Go=new Intl.NumberFormat("en-US");function Tm(r,n){let e=n===1?"row":"rows";return`${Go.format(r)} of ${Go.format(n)} ${e}`}var se=class extends Sm{constructor(){super(...arguments);this.dataFiles=[];this.activeDataFile="";this.search="";this.chips=[];this.visibleCount=0;this.totalCount=0;this.layout=new $e(this,Rm);this.draft=new Et(this,{delayMs:Cm,sendUnchanged:!0,send:e=>{w(this,"search-change",{value:e})}});this.onDataFileChange=e=>{let t=e.target.value;t&&t!==this.activeDataFile&&w(this,"data-file-change",{dataFile:t})};this.onSearchInput=e=>{this.draft.input(e.target.value)};this.onSearchKeyDown=e=>{e.key==="Enter"&&this.draft.commit()};this.onClearSearch=()=>{this.draft.reset(""),this.draft.commit(""),this.renderRoot.querySelector("#search-input")?.focus()};this.onAllRowsClick=()=>{this.draft.reset(""),w(this,"filters-clear",null)};this.onColumnsClick=e=>{let t=e.currentTarget;w(this,"columns-open",{anchor:t.getBoundingClientRect()})};this.onExportClick=e=>{let t=e.currentTarget;w(this,"export-open",{anchor:t.getBoundingClientRect()})}}willUpdate(e){e.has("search")&&this.draft.sync(this.search)}render(){let e=this.chips.length===0&&this.search.trim()===""&&this.draft.draft.trim()==="",t=this.visibleCount<this.totalCount,o=!this.layout.isWide;return er`
      <div class="toolbar-row">
        ${this.renderFileSelect()}
        <div class="search">
          <agys-icon class="search-icon" name="search"></agys-icon>
          <input
            id="search-input"
            class="field"
            type="text"
            placeholder="Search all fields"
            aria-label="Search all fields"
            autocomplete="off"
            .value=${Cl(this.draft.draft)}
            @input=${this.onSearchInput}
            @keydown=${this.onSearchKeyDown}
          />
          ${this.draft.draft?er`
                <agys-button
                  id="clear-search"
                  variant="ghost"
                  icon-only
                  leading-icon="close"
                  label="Clear search"
                  tooltip="Clear search"
                  @click=${this.onClearSearch}
                ></agys-button>
              `:Rl}
        </div>
        <span class="toolbar-divider" aria-hidden="true"></span>
        <agys-button
          id="columns-button"
          variant="ghost"
          leading-icon="view_column"
          ?icon-only=${o}
          label="Columns"
          haspopup="dialog"
          @click=${this.onColumnsClick}
        >
          Columns
        </agys-button>
        <agys-button
          id="export-button"
          variant="primary"
          leading-icon="download"
          trailing-icon="expand_more"
          ?icon-only=${o}
          label="Export"
          haspopup="dialog"
          @click=${this.onExportClick}
        >
          Export
        </agys-button>
      </div>
      <div class="badge-bar" role="group" aria-label="Filters">
        <button
          id="all-rows-button"
          class="pill ${e?"active":""}"
          aria-pressed=${e?"true":"false"}
          @click=${this.onAllRowsClick}
        >
          <span>All rows</span>
          <span class="pill-count"
            >${Go.format(this.totalCount)}</span
          >
        </button>
        ${this.chips.map(a=>er`
            <span class="pill active removable">
              <span class="pill-text" title=${a.label}>${a.label}</span>
              <button
                class="pill-remove icon-button"
                aria-label="Remove filter ${a.label}"
                title="Remove filter"
                @click=${()=>{w(this,"filter-clear",{columnId:a.id})}}
              >
                <agys-icon name="close" size="sm"></agys-icon>
              </button>
            </span>
          `)}
        <span class="shown" role="status"
          >${t?Tm(this.visibleCount,this.totalCount):""}</span
        >
      </div>
    `}renderFileSelect(){let e=this.dataFiles.length>0?this.dataFiles:this.activeDataFile?[this.activeDataFile]:[];if(e.length===0)return Rl;let t=this.activeDataFile||e[0];return er`
      <div class="file-select-wrap" title=${t}>
        <agys-icon class="file-icon" name="table_chart"></agys-icon>
        <select
          id="data-file-select"
          class="field"
          aria-label="Dataset file"
          .value=${Cl(t)}
          @change=${this.onDataFileChange}
        >
          ${e.map(o=>er`
              <option value=${o} ?selected=${o===t}>
                ${Cr(o)}
              </option>
            `)}
        </select>
      </div>
    `}};se.styles=[dt,kl,Pt,xm`
      :host {
        display: flex;
        flex-direction: column;
        gap: 6px;
        padding: var(--agys-space-2) var(--agys-space-3);
        color: var(--agys-ink);
        font-family: var(--agys-font);
        font-size: 12px;
      }

      .toolbar-row {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: var(--agys-space-2);
      }

      .file-select-wrap {
        position: relative;
        display: inline-flex;
        align-items: center;
        flex: 0 1 auto;
        max-width: 240px;
      }

      .file-icon {
        position: absolute;
        left: var(--agys-space-2);
        color: var(--agys-ink-soft);
        pointer-events: none;
      }

      #data-file-select {
        padding: 0 24px 0 28px;
        font-family: var(--agys-font-mono);
        font-size: 11px;
        cursor: pointer;
        text-overflow: ellipsis;
      }

      .search {
        position: relative;
        display: flex;
        align-items: center;
        flex: 1 1 200px;
        min-width: 160px;
      }

      .search-icon {
        position: absolute;
        left: var(--agys-space-2);
        color: var(--agys-ink-soft);
        pointer-events: none;
      }

      #search-input {
        padding: 0 28px;
      }

      #clear-search {
        position: absolute;
        right: 0;
      }

      .toolbar-divider {
        width: 1px;
        height: 20px;
        background: var(--agys-rule);
        flex-shrink: 0;
      }

      .shown {
        margin-left: auto;
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
        color: var(--agys-ink-soft);
      }
    `],p([Mt({attribute:!1})],se.prototype,"dataFiles",2),p([Mt()],se.prototype,"activeDataFile",2),p([Mt()],se.prototype,"search",2),p([Mt({attribute:!1})],se.prototype,"chips",2),p([Mt({type:Number})],se.prototype,"visibleCount",2),p([Mt({type:Number})],se.prototype,"totalCount",2),se=p([km("curated-dataset-table-toolbar")],se);var Lm="Could not load the table library. Check the network and reload.",Mm="This data file has no rows",Am=35e3,le=class extends Em{constructor(){super(...arguments);this.updateState=()=>{};this.fileAccess=A;this.tableModel=new mn;this.popovers=new wn(this);this.scrollRef=Tl();this.verifyStatusRef=Tl();this.verifyingSources=!1;this.verifyQueued=!1;this.verifyError="";this.verifySawBusy=!1;this.verifyResetTimer=null;this.libStatus="loading";this.libsRequested=!1;this.headerPlan=[];this.displayRows=[];this.virtual=!1;this.scrollResetPending=!1;this.revealedSource=null;this.measureRow=Es(()=>this.rowVirtualizer?.getVirtualizer());this.onColumnFiltersChange=e=>{this.updateState({view:{columnFilters:e}})};this.onSearchChange=e=>{this.updateState({view:{search:e.detail.value}})};this.onFilterClear=e=>{let t=this.state?.view.columnFilters??[];this.updateState({view:{columnFilters:t.filter(o=>o.id!==e.detail.columnId)}})};this.onFiltersClear=()=>{this.updateState({view:{columnFilters:[],search:""}})};this.onColumnsOpen=e=>{this.popovers.toggleColumns(e.detail.anchor)};this.onExportOpen=e=>{this.popovers.toggleExport(e.detail.anchor)};this.runExport=e=>{if(!this.state||!this.table)return Promise.reject(new Error(Mm));let{data:t,view:o}=this.state,a=this.table.getPrePaginatedRowModel().rows.map(i=>i.original);return js({format:e,rows:a,columns:rn(t.columns,o),activeDataFile:t.activeDataFile??t.spec.dataFile,fileAccess:this.fileAccess})};this.onColumnVisibilityChange=e=>{let t=new Set(this.state?.view.hiddenColumns??[]);for(let o of e.detail.ids)e.detail.visible?t.delete(o):t.add(o);this.updateState({view:{hiddenColumns:[...t]}})};this.onColumnMove=e=>{if(!this.state)return;let{data:t,view:o}=this.state,{sourceId:a,targetId:i,side:s}=e.detail,l=_s(o.columnOrder,t.columns,a,i,s);l!==o.columnOrder&&this.updateState({view:{columnOrder:l}})};this.onViewReset=()=>{this.popovers.close();let e=this.state?.data.columns??be;this.updateState({view:He(e)})};this.onSortToggle=e=>{let t=this.state?.view.sorting??[],{columnId:o,multi:a}=e.detail;this.updateState({view:{sorting:un(t,o,a)}})};this.onExpandAllToggle=()=>{if(!this.state)return;let{data:e,view:t,session:o}=this.state,a=zo(e.columns,e.rows,t.expandedGroups,o.expanded);this.updateState(a?Xs():Js(e))};this.onFilterOpen=e=>{this.popovers.toggleFilter(e.detail.columnId,e.detail.anchor)};this.onGroupToggle=e=>{this.toggleGroup(e.detail.groupId)};this.toggleGroup=e=>{this.updateState(Ys(this.state?.view.expandedGroups??[],e))};this.toggleRow=e=>{this.updateState(Qs(this.state?.session.expanded??{},e))};this.toggleSource=(e,t)=>{this.popovers.toggleSource(e,t,this.state?.data.columns??be)};this.onFilterChange=e=>{this.table?.getColumn(e.detail.columnId)?.setFilterValue(e.detail.value)};this.onPageChange=e=>{this.updateState({session:{pageIndex:e.detail.pageIndex}})};this.onPageSizeChange=e=>{this.updateState({view:{pageSize:e.detail.pageSize}})};this.onSubSortChange=e=>{let t=this.state?.session.subSorting??{};this.updateState({session:{subSorting:{...t,[e.detail.key]:e.detail.sorting}}})};this.onVerifySources=async()=>{let e=window.sidecar?.agent?.sendMessage,t=window.sidecar?.conversationId,o=this.state;if(!e||!t||!o||this.verifyingSources||this.verifyQueued||ct(o.data))return;let a=o.data.activeDataFile??o.data.spec.dataFile??"curated_dataset.json",i=`Run the dataset-curator provenance verification step for ${JSON.stringify(a)}: add per-field quotes, run verify_provenance.py per paper, merge the results, then call update_run with reload: true.`;this.verifyError="",this.verifyingSources=!0;try{let s=await e(i,t);v(s)&&(s.error||s.ok===!1)?this.verifyError=typeof s.error=="string"&&s.error?s.error:"Could not send verification request.":(this.verifyQueued=!0,this.verifySawBusy=!1,this.clearVerifyResetTimer(),this.verifyResetTimer=setTimeout(()=>{this.verifyResetTimer=null,this.verifySawBusy||(this.verifyQueued=!1)},Am),this.verifyStatusRef.value?.show("Verification requested"))}catch(s){this.verifyError=s instanceof Error&&s.message?s.message:"Could not send verification request."}finally{this.verifyingSources=!1}};this.popoverHandlers={onColumnVisibilityChange:this.onColumnVisibilityChange,onColumnMove:this.onColumnMove,onViewReset:this.onViewReset,runExport:this.runExport,onFilterChange:this.onFilterChange,onFilterClear:this.onFilterClear}}connectedCallback(){super.connectedCallback(),this.attachLibs()}disconnectedCallback(){super.disconnectedCallback(),this.clearVerifyResetTimer()}clearVerifyResetTimer(){this.verifyResetTimer!==null&&(clearTimeout(this.verifyResetTimer),this.verifyResetTimer=null)}attachLibs(){if(this.libStatus!=="loading")return;let e=fs(),t=Gr();if(e===void 0||t===void 0){this.libsRequested||(this.libsRequested=!0,Promise.all([gs(),Kr()]).then(()=>{this.attachLibs()}));return}e===null?this.libStatus="missing":(this.features=sl(e),this.tableController=new e.TableController(this),t&&(this.rowVirtualizer=cl(t,this,{getScrollElement:()=>this.scrollRef.value??null,estimateSize:o=>Cs(this.displayRows[o]),getItemKey:o=>this.displayRows[o]?.key??o})),this.libStatus="ready"),this.requestUpdate()}willUpdate(){let e=this.state;if(!e)return;let{model:t,dataChanged:o,resetScroll:a}=this.tableModel.update(e);if(this.model=t,o?(this.popovers.close(),this.verifyError="",this.verifyQueued=!1,this.verifySawBusy=!1,this.clearVerifyResetTimer()):this.verifyQueued&&(ct(e.data)?(this.verifySawBusy=!0,this.clearVerifyResetTimer()):this.verifySawBusy&&(this.verifyQueued=!1,this.verifySawBusy=!1)),this.scrollResetPending||=a,!this.tableController||!this.features||e.data.rows.length===0){this.table=void 0,this.headerPlan=[],this.displayRows=[];return}let i=this.tableController.table(ll(this.features,e,t,this.onColumnFiltersChange));this.table=i,this.headerPlan=xs(i.getHeaderGroups());let s=i.getRowModel().rows;this.displayRows=this.tableModel.displayRows(s,e.session.expanded),this.virtual=this.displayRows.length>ws;let l=this.rowVirtualizer?.getVirtualizer();l?.setOptions({...l.options,count:this.displayRows.length,enabled:this.virtual})}updated(){this.scrollResetPending&&(this.scrollResetPending=!1,this.scrollRef.value&&(this.scrollRef.value.scrollTop=0));let e=this.state?.session.tableSource??null;e!==this.revealedSource&&(this.revealedSource=e,requestAnimationFrame(()=>{let t=this.renderRoot,o=this.shadowRoot?.activeElement;((o?.matches("td[aria-current]")?o:null)??t.querySelector("td[aria-current]")??t.querySelector("tr[aria-current]"))?.scrollIntoView({block:"nearest"})}))}render(){let e=this.state,t=this.verifyError?{kind:"error",message:this.verifyError,details:"",canRetry:!1}:null,o=e?Ut(e.data,m=>this.fileAccess.displayPath(m)):null,a=t??o??(this.libStatus==="missing"?{kind:"error",message:Lm,details:"",canRetry:!1}:null),i=!!(a&&a.kind==="error"),s=!!(e&&!e.data.isLoading&&Ci(e.data.rows)),l=!!(window.sidecar?.agent?.sendMessage&&window.sidecar?.conversationId),d=(e?ct(e.data):!1)||this.verifyingSources||this.verifyQueued,u=this.verifyingSources||this.verifyQueued?"Verification already requested":"Wait for the agent to finish before verifying sources",h=l?'Sources are per paper, not per cell: this first pass is unverified. If the agent is done, click "Verify sources" to instruct the agent to add per-cell evidence.':"Sources are per paper, not per cell: this first pass is unverified.";return fe`
      ${_r(a,"table-error",()=>{w(this,"retry-load",null)})}
      <div class="note-banner" ?data-empty=${!s}>
        ${s?fe`<span class="note-text">${h}</span>`:At}
        <div class="note-actions">
          <agys-status
            class="verify-status"
            ${El(this.verifyStatusRef)}
          ></agys-status>
          ${s&&l?fe`<agys-button
                class="verify-sources-btn"
                ?disabled=${d}
                .tooltip=${d?u:""}
                @click=${this.onVerifySources}
              >
                Verify sources
              </agys-button>`:At}
        </div>
      </div>
      ${e?this.renderContent(e,i):At}
    `}renderContent(e,t){let{data:o,view:a,session:i}=e,s=o.rows.length>0;if(o.isLoading&&!s||s&&!this.table&&this.libStatus!=="missing")return fe`
        <div class="skeleton-wrap" aria-busy="true" aria-label="Loading records">
          <div class="skeleton-row"></div>
          <div class="skeleton-row"></div>
          <div class="skeleton-row"></div>
          <div class="skeleton-row"></div>
        </div>
      `;let l=o.dataFiles??[];return fe`
      ${s||l.length>1?fe`
            <curated-dataset-table-toolbar
              .dataFiles=${l}
              .activeDataFile=${o.activeDataFile??o.spec.dataFile??""}
              .search=${a.search}
              .chips=${this.model?.chips??[]}
              .visibleCount=${i.visibleRecordCount}
              .totalCount=${o.rows.length}
              @search-change=${this.onSearchChange}
              @filter-clear=${this.onFilterClear}
              @filters-clear=${this.onFiltersClear}
              @columns-open=${this.onColumnsOpen}
              @export-open=${this.onExportOpen}
            ></curated-dataset-table-toolbar>
          `:At}
      ${this.table?this.renderBody(this.table,e):t?At:this.renderEmpty(e)}
      ${this.popovers.render(this.table,e,this.popoverHandlers)}
    `}renderEmpty({data:e}){let t=qs(e.resultStatus,e.rows.length)??"No records loaded yet.";return fe`
      <div class="status-box">
        <agys-icon name="table_rows" size="lg"></agys-icon>
        <span>${t}</span>
      </div>
    `}renderBody(e,t){let{view:o,session:a}=t,i=this.model,s=e.getPrePaginatedRowModel().rows.length,l=e.getVisibleLeafColumns().length,c=0;for(let f of e.getVisibleLeafColumns())c+=i.widths[f.id]??120;let{items:d,top:u,bottom:h}=Jr(this.displayRows.length,this.virtual?this.rowVirtualizer?.getVirtualizer():void 0,f=>this.displayRows[f].key),m=this.headerPlan.length,g={colCount:l,headerCount:m,expanded:a.expanded,sourceRecord:a.tableSource?.recordIndex??null,sourceField:a.tableSource?.field??null,pinnedLeft:i.pinnedLeft,measureRow:this.measureRow,toggleRow:this.toggleRow,toggleGroup:this.toggleGroup,toggleSource:this.toggleSource,hoverSource:this.popovers.hoverSource,unhoverSource:this.popovers.unhoverSource};return fe`
      <div
        class="table-wrap"
        ${El(this.scrollRef)}
        @scroll=${this.popovers.close}
        @sort-toggle=${this.onSortToggle}
        @expand-all-toggle=${this.onExpandAllToggle}
        @filter-open=${this.onFilterOpen}
        @group-toggle=${this.onGroupToggle}
        @column-move=${this.onColumnMove}
        @sub-sort-change=${this.onSubSortChange}
      >
        <div class="table-sizer">
          <table
            style=${Fm({width:`${c}px`})}
            aria-rowcount=${m+this.displayRows.length}
          >
            <thead>
              ${il(e,this.headerPlan,{widths:i.widths,pinnedLeft:i.pinnedLeft,multiSort:o.sorting.length>1,allExpanded:zo(t.data.columns,t.data.rows,o.expandedGroups,a.expanded)})}
            </thead>
            <tbody>
              ${s===0?fe`
                    <tr>
                      <td colspan=${l}>
                        <div class="status-box">No matching records.</div>
                      </td>
                    </tr>
                  `:fe`
                    ${wt(u,l)}
                    ${$m(d,f=>f.key,f=>{let b=this.displayRows[f.index];return b?rl(b,f.index,g):At})}
                    ${wt(h,l)}
                  `}
            </tbody>
          </table>
        </div>
      </div>
      <curated-dataset-pagination
        .pageIndex=${a.pageIndex}
        .pageCount=${Math.max(1,e.getPageCount())}
        .pageSize=${o.pageSize}
        .totalRows=${s}
        @page-change=${this.onPageChange}
        @page-size-change=${this.onPageSizeChange}
      ></curated-dataset-pagination>
    `}};le.styles=[dn,nl],p([Ko({context:G,subscribe:!0}),It()],le.prototype,"state",2),p([Ko({context:Sr,subscribe:!0}),It()],le.prototype,"updateState",2),p([Ko({context:_,subscribe:!0}),It()],le.prototype,"fileAccess",2),p([It()],le.prototype,"verifyingSources",2),p([It()],le.prototype,"verifyQueued",2),p([It()],le.prototype,"verifyError",2),le=p([Pm("curated-dataset-data-table")],le);var Om=[{id:"DATA_TABLE",label:"Data Table",panelId:"data-table-panel",disabledReason:"Opens once the pipeline extracts records."},{id:"PIPELINE",label:"Pipeline",panelId:"pipeline-panel",disabledReason:""},{id:"PAPERS",label:"Papers",panelId:"papers-panel",disabledReason:"No source papers loaded."}];function kn(r,n){switch(r){case"DATA_TABLE":return n.rows.length>0||!!n.resultStatus||!!n.errorMessage||!!n.refreshError||!!n.spec.message||n.spec.status==="error"||(n.dataFiles?.length??0)>1;case"PAPERS":return(n.papers?.length??0)>0||n.inputs.length>0;default:return!0}}var tt=class extends Dm{constructor(){super(...arguments);this.controller=new Pr(this);this.activeTab="DATA_TABLE";this.papersSource=null;this.userSelectedTab=!1;this.tabData=null;this.onTabChange=e=>{let t=e.target.value;this.selectTab(t)||e.preventDefault()};this.onSourceView=e=>{this.activeTab==="PAPERS"?this.papersSource=e.detail:this.controller.update({session:{tableSource:e.detail}})};this.onSourceClose=()=>{this.activeTab==="PAPERS"?this.papersSource=null:this.controller.update({session:{tableSource:null}})}}reset(){this.papersSource=null,this.userSelectedTab=!1,this.tabData=null,this.activeTab="DATA_TABLE",this.controller.reset()}willUpdate(){let{data:e}=this.controller.getState();e!==this.tabData&&(this.tabData=e,this.pickTab(e))}pickTab(e){let t=e.rows.length>0||!!e.resultStatus,o=e.spec.status==="ready"&&t,a=!t&&(e.spec.live!==null||e.spec.status==="running");kn(this.activeTab,e)||(this.activeTab=a||!kn("DATA_TABLE",e)?"PIPELINE":"DATA_TABLE"),this.userSelectedTab||(a?this.activeTab="PIPELINE":o&&(this.activeTab="DATA_TABLE"))}selectTab(e){return kn(e,this.controller.getState().data)?(this.userSelectedTab=!0,this.activeTab=e,!0):!1}render(){let{data:e,session:t}=this.controller.getState(),o=this.activeTab;return Pl`
      <header class="app-header">
        <agys-tabs
          aria-label="Dataset views"
          .value=${o}
          @change=${this.onTabChange}>
          ${Om.map(a=>this.renderTab(a,e))}
        </agys-tabs>
        <curated-dataset-header></curated-dataset-header>
      </header>
      <div
        class="tab-content"
        @source-view=${this.onSourceView}
        @source-close=${this.onSourceClose}>
        <div
          id="data-table-panel"
          class="panel table-panel"
          role="tabpanel"
          aria-labelledby="tab-${"DATA_TABLE"}"
          ?hidden=${o!=="DATA_TABLE"}>
          <curated-dataset-split-pane .open=${t.tableSource!==null}>
            <curated-dataset-data-table slot="start"></curated-dataset-data-table>
            <curated-dataset-source-pane
              slot="end"
              .source=${t.tableSource}
            ></curated-dataset-source-pane>
          </curated-dataset-split-pane>
        </div>
        <div
          id="pipeline-panel"
          class="panel scroll-panel"
          role="tabpanel"
          aria-labelledby="tab-${"PIPELINE"}"
          ?hidden=${o!=="PIPELINE"}>
          <curated-dataset-pipeline-tab></curated-dataset-pipeline-tab>
        </div>
        <div
          id="papers-panel"
          class="panel table-panel"
          role="tabpanel"
          aria-labelledby="tab-${"PAPERS"}"
          ?hidden=${o!=="PAPERS"}>
          <curated-dataset-split-pane .open=${this.papersSource!==null}>
            <curated-dataset-papers-tab slot="start"></curated-dataset-papers-tab>
            <curated-dataset-source-pane
              slot="end"
              .source=${this.papersSource}
            ></curated-dataset-source-pane>
          </curated-dataset-split-pane>
        </div>
      </div>
    `}renderTab(e,t){let o=kn(e.id,t);return Pl`
      <agys-tab
        id="tab-${e.id}"
        data-tab=${e.id}
        value=${e.id}
        aria-controls=${e.panelId}
        ?disabled=${!o}
        title=${o?_m:e.disabledReason}>
        ${e.label}
      </agys-tab>
    `}};tt.styles=[Im`
      :host {
        display: flex;
        flex-direction: column;
        height: 100%;
        min-height: 0;
        overflow: hidden;
        font-family: var(--agys-font);
        color: var(--agys-ink);
        background: var(--agys-canvas);
      }

      /* The tabs sit at the top, with the active tab's underline on the
         header's bottom rule; the status sits centred on the right. */
      .app-header {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: var(--agys-space-3);
        flex-shrink: 0;
        padding: var(--agys-space-1) var(--agys-space-3) 0 var(--agys-space-1);
        border-bottom: 1px solid var(--agys-rule);
      }

      .app-header agys-tabs {
        margin-bottom: -1px;
      }

      .app-header curated-dataset-header {
        align-self: center;
      }

      .tab-content {
        flex: 1;
        min-height: 0;
        display: flex;
        flex-direction: column;
      }

      .panel {
        flex: 1;
        min-height: 0;
      }

      /* The data table and split pane own their scroll boxes, so their panels
         only pass the height down. */
      .table-panel {
        display: flex;
        flex-direction: column;
      }

      .table-panel > * {
        flex: 1;
        min-height: 0;
      }

      .scroll-panel {
        overflow: auto;
      }

      /* Beats the display rules above, which would otherwise win over the
         browser's own [hidden] rule. */
      .panel[hidden] {
        display: none;
      }
    `],p([$l()],tt.prototype,"activeTab",2),p([$l()],tt.prototype,"papersSource",2),tt=p([Nm("curated-dataset-main-view")],tt);var Fl=We(r=>{let n=La(r.records);return{files:r,rows:n,columns:Wa(r.fields,n),...ln(r.inputs,n)}});function Ll(r,n){let{files:e,rows:t,columns:o,papers:a,unmatchedPaperRecords:i}=n,s=e.error,l=!!s?.transient;return{rows:t,columns:o,inputs:e.inputs,spec:r,isLoading:!1,errorMessage:s&&!l?s.message:null,errorCause:s&&!l?s.cause??null:null,refreshError:s&&l?s.cause??s.message:null,resultStatus:e.resultStatus,dataFiles:e.dataFiles,activeDataFile:e.activeDataFile,papers:a,unmatchedPaperRecords:i}}var jo=2e3,Ml=3e4,Al=6e4,Vm=new Set(["done","error","waiting","idle","stalled"]);function Il(r){return r!==null&&Vm.has(r.status)}function zm(r,n){let e=new URL("./api/live",r);return e.searchParams.set("conversationId",n),e.href}async function Jo(r,n){try{let e=await O(zm(r,n),{cache:"no-store"});if(!e.ok)return;let t=await e.json();return typeof t=="object"&&t!==null&&"live"in t?t.live:void 0}catch{return}}var Rn=class{constructor(n,e=jo){this.poll=n;this.intervalMs=e;this.timer=null;this.running=!1;this.generation=0;this.fastMs=e}start(){this.running||(this.running=!0,this.loop(++this.generation))}setInterval(n){this.intervalMs=n}pollNow(){!this.running||this.timer===null||this.intervalMs<=this.fastMs||(clearTimeout(this.timer),this.timer=null,this.loop(this.generation))}stop(){this.running=!1,this.generation++,this.timer!==null&&clearTimeout(this.timer),this.timer=null}async loop(n){try{await this.poll()}catch(e){console.warn("[CuratedDatasetViewer] live poll failed:",e)}n===this.generation&&(this.timer=setTimeout(()=>{this.timer=null,this.loop(n)},this.intervalMs))}};function Dl(r){let{columns:n}=r;if(n.leaves.length===0)return{view:null,initialApplied:!1};if(r.pendingView!==null){let e=r.needsInitialView||r.dataFileChanged?He(n):r.current;return{view:ro({...e,...r.pendingView},n),initialApplied:!0}}return r.needsInitialView||r.dataFileChanged?{view:He(n),initialApplied:!0}:n!==r.previousColumns?{view:ro(r.current,n),initialApplied:!1}:{view:null,initialApplied:!1}}var tr=class{constructor(){this.files=null;this.dataset=null;this.readyLoaded=null;this.viewLoaded=!1;this.pendingView=null;this.needsInitialView=!0;this.lastStateViewJson=null;this.postedViewJson=null;this.selectedDataFile=null}recordPostedView(n){this.postedViewJson=v(n)?JSON.stringify(n):null}activeDataFile(n){return this.selectedDataFile!==null&&(!n.includes(this.selectedDataFile)||this.selectedDataFile===n[0])&&(this.selectedDataFile=null),this.selectedDataFile??n[0]??null}readSavedView(n){let e=v(n.view)?n.view:null,t=e?JSON.stringify(e):null;if(this.viewLoaded&&t===this.lastStateViewJson)return;let o=this.viewLoaded&&this.lastStateViewJson!==null;if(this.viewLoaded=!0,this.lastStateViewJson=t,e===null){o&&(this.pendingView=null,this.needsInitialView=!0,this.postedViewJson=null);return}t!==this.postedViewJson&&(this.pendingView=this.pendingView?{...this.pendingView,...e}:e,this.postedViewJson=null)}cachedFiles(n){return this.files?.key===n?this.files:null}hasPendingRetry(){return!!this.dataset?.files.error?.transient}hasReadyRows(n,e){return this.readyLoaded!==null&&this.readyLoaded.revision===n&&this.readyLoaded.dataFile===e&&this.dataset!==null&&this.dataset.files.activeDataFile===e&&this.dataset.rows.length>0}invalidateFiles(){this.files=null}load(n,e,t,o){let a=this.dataset,i=e;n.error?.transient&&a!==null&&a.files.activeDataFile===n.activeDataFile&&a.rows.length>0&&(i={...a,files:n,...n.inputs.length>0?ln(n.inputs,a.rows):{}}),this.files=n.error?null:n,this.dataset=i,o.status==="ready"&&i.rows.length>0?n.error?(!n.error.transient||this.readyLoaded?.revision!==o.revision||this.readyLoaded.dataFile!==n.activeDataFile)&&(this.readyLoaded=null):this.readyLoaded={revision:o.revision,dataFile:n.activeDataFile}:this.readyLoaded=null;let s=Dl({current:t,columns:i.columns,previousColumns:a?.columns??null,dataFileChanged:a!==null&&a.files.activeDataFile!==n.activeDataFile,pendingView:this.pendingView,needsInitialView:this.needsInitialView});return s.initialApplied&&(this.pendingView=null,this.needsInitialView=!1),{dataset:i,view:s.view}}};var Hm=1e3,Bm=65536;function _l(r){return vt((n,e)=>{if(JSON.stringify(e).length>Bm){console.warn("[CuratedDatasetViewer] Skipping view save: view exceeds 64 KiB limit.");return}r({conversationId:n,view:e})},Hm)}function Cn(r){return JSON.stringify(r.run??null)}var Nl="An unexpected error occurred while loading data.",Tn=class{constructor(n,e={}){this.ctx=n;this.container=null;this.mainView=null;this.fileAccess=null;this.currentConvId=null;this.session=new tr;this.loadSeq=0;this.liveSeq=0;this.baseUrl="";this.live=null;this.lastRawState=null;this.lastRunKey=null;this.lastCtx=null;this.liveWait=null;this.idleSince=null;this.saveView=_l(n=>{this.session.recordPostedView(n.view),this.lastCtx?.postState(n).catch(e=>{console.warn("[CuratedDatasetViewer] Failed to save view:",e)})});this.onWake=()=>{document.visibilityState!=="hidden"&&this.poller.pollNow()};this.pollMs=e.pollMs??jo,this.idlePollMs=e.idlePollMs??Ml,this.idleAfterMs=e.idleAfterMs??Al,this.poller=new Rn(()=>this.pollLive(),this.pollMs)}async init(n){this.container=n,n.textContent="",window.addEventListener("focus",this.onWake),document.addEventListener("visibilitychange",this.onWake),document.documentElement.addEventListener("pointerenter",this.onWake);let e=document.createElement("curated-dataset-main-view");this.fileAccess=new kr(()=>this.currentConvId,this.baseUrl),e.controller.setFileAccess(this.fileAccess),e.controller.onViewChange=({view:t})=>{this.currentConvId!==null&&this.session.selectedDataFile===null&&this.saveView(this.currentConvId,t)},e.addEventListener("data-file-change",({detail:t})=>{let o=t.dataFile,a=this.session.dataset?.files.activeDataFile??this.session.selectedDataFile;o&&o!==a&&(this.saveView.cancel(),this.session.selectedDataFile=o,this.show())}),e.addEventListener("retry-load",()=>{this.session.invalidateFiles(),this.show()}),n.appendChild(e),this.mainView=e,console.log("[CuratedDatasetViewer] Initialised.")}getStateKey(n){return ti(n,this.ctx?.getConversationId()??"")}resetConversation(n){this.loadSeq++,this.liveSeq++,this.currentConvId=n,this.lastRunKey=null,this.saveView.cancel(),this.session=new tr,this.liveWait=null,this.poller.stop(),this.poller.setInterval(this.pollMs),this.live=null,this.idleSince=null,this.fileAccess?.clear(),this.mainView?.reset()}async destroy(){window.removeEventListener("focus",this.onWake),document.removeEventListener("visibilitychange",this.onWake),document.documentElement.removeEventListener("pointerenter",this.onWake),this.resetConversation(null),this.lastRawState=null,this.lastCtx=null,this.fileAccess=null,this.container?.replaceChildren(),this.container=null,this.mainView=null}async pollLive(){let n=this.lastCtx,e=this.currentConvId;if(!n||!e)return;let t=++this.liveSeq,o=await Jo(n.baseUrl,e);if(o===void 0||t!==this.liveSeq)return;this.updatePollInterval(o);let a=JSON.stringify(o)===JSON.stringify(this.live);this.live=o,!(a&&!this.session.hasPendingRetry())&&await this.show()}updatePollInterval(n){let e=this.lastRawState,t=e?Vt(e,n).live:null;if(!e||!t||!Il(t)){this.idleSince=null,this.poller.setInterval(this.pollMs);return}let o=Cn(e),a=t.updatedAt,i=Date.now(),s=this.idleSince?.run===o&&this.idleSince.updatedAt===a?this.idleSince:{run:o,updatedAt:a,ms:i};this.idleSince=s;let l=i-s.ms>=this.idleAfterMs?this.idlePollMs:this.pollMs;this.poller.setInterval(l)}updatePolling(n){V(n.run)!==null&&this.currentConvId?(this.idleSince!==null&&this.idleSince.run!==Cn(n)&&(this.idleSince=null,this.poller.pollNow(),this.poller.setInterval(this.pollMs)),this.poller.start()):(this.poller.stop(),this.poller.setInterval(this.pollMs),this.live=null,this.idleSince=null,this.liveWait=null)}awaitLive(n,e,t){if(V(n.run)===null)return Promise.resolve();let o=`${e}:${Cn(n)}`;if(this.liveWait?.key!==o){let a=++this.liveSeq,i=Jo(t.baseUrl,e).then(s=>{s!==void 0&&a===this.liveSeq&&(this.live=s)});this.liveWait={key:o,done:i}}return this.liveWait.done}async show(){let n=this.mainView?.controller,e=this.lastRawState,t=this.currentConvId;if(!n||!e||t===null)return{status:"rendered"};let o=this.session,a=Vt(e,this.live),i=Zn(a.dataFile,a.dataFiles),s=o.activeDataFile(i);this.fileAccess?.setRunRoot(si(s??void 0));let l=ri(t,a,s,i),c=o.cachedFiles(l),d=++this.loadSeq,u=o.dataset,h=u!==null&&u.files.activeDataFile===s,m=u!==null&&h&&u.rows.length>0,g=o.hasReadyRows(a.revision,s);if(!c){let f=n.getState().data;m||h&&u?.files.error?n.setData({...f,spec:a}):n.setData({...f,spec:a,isLoading:!0,errorMessage:null,errorCause:null,refreshError:null})}try{let f=oi(this.baseUrl,t),b=c??{...await Gs(f,a,s,m,g),key:l,dataFiles:i};if(d!==this.loadSeq)return{status:"rendered"};let y=Fl(b),{dataset:x,view:N}=o.load(b,y,n.getState().view,a);return n.setData(Ll(a,x),N),b.error&&!b.error.transient?{status:"failed",message:b.error.message}:{status:"rendered"}}catch(f){return d!==this.loadSeq?{status:"rendered"}:(console.error("[CuratedDatasetViewer] loading the run files failed:",f),n.setData({...n.getState().data,spec:a,isLoading:!1,errorMessage:Nl,errorCause:null,refreshError:null}),{status:"failed",message:Nl})}}async reconcile(n,e){if(!this.mainView)throw new Error("The curated dataset view is not mounted.");let t=e.getConversationId();t!==this.currentConvId&&this.resetConversation(t);let o=V(n.run)!==null?`${t}:${Cn(n)}`:null;return o!==this.lastRunKey&&(this.loadSeq++,this.liveSeq++,this.liveWait=null,this.session.invalidateFiles(),this.lastRunKey=o),this.lastRawState=n,this.lastCtx=e,this.session.readSavedView(n),this.baseUrl=e.baseUrl,this.fileAccess?.setBaseUrl(e.baseUrl),await this.awaitLive(n,t,e),this.updatePolling(n),this.show()}};An({factory:r=>new Tn(r)},{logPrefix:"CuratedDatasetViewer"});
