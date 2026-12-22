var io=Object.defineProperty;var ro=Object.getOwnPropertyDescriptor;var m=(i,t,e,n)=>{for(var o=n>1?void 0:n?ro(t,e):t,r=i.length-1,s;r>=0;r--)(s=i[r])&&(o=(n?s(t,e,o):s(o))||o);return n&&o&&io(t,e,o),o};function ze(i,t,e){let n=document.createElement(i);return n.className=t,e!==void 0&&(n.textContent=e),n}var K=class i extends Event{constructor(e,n){super(i.TYPE,{bubbles:!0,composed:!0});this.errorMessage=e;this.details=n}static{this.TYPE="viewer-error"}};var Mt="/api/events",Tt="/api/mutate",_t="/api/notify";function so(i){try{let t=i instanceof Request?i.url:i;return new URL(t,window.location.href)}catch{return null}}function ao(i){return i.origin!=="null"&&window.location.origin!=="null"?i.origin===window.location.origin:i.protocol===window.location.protocol&&i.host===window.location.host}function ie(i,t){let e=so(i);if(!e||!ao(e))return fetch(i,t);let n=window.sidecar;if(typeof n?.fetch=="function")return n.fetch(i,t);if(typeof i=="string"||i instanceof URL){let o=new URLSearchParams(window.location.search).get("token");return o&&e.searchParams.set("token",o),fetch(e.toString(),t)}return fetch(i,t)}import{css as U,html as T,LitElement as q,nothing as I,render as ue}from"lit";import{customElement as lo,property as xe}from"lit/decorators";var pe="agys-dismiss",J=class extends q{constructor(){super(...arguments);this.message="";this.details="";this.dismissible=!1;this.tone="error"}connectedCallback(){super.connectedCallback(),this.syncEmpty()}willUpdate(){this.syncEmpty()}updated(){this.syncActionTone()}syncEmpty(){this.toggleAttribute("empty",!this.message)}syncActionTone(){let e=this.shadowRoot?.querySelector('slot[name="action"]');if(!e)return;let n=this.tone==="warning"?"warn":"danger";for(let o of e.assignedElements({flatten:!0})){let r=o.localName==="agys-button"?[o]:o.querySelectorAll("agys-button");for(let s of r)s.getAttribute("variant")!==n&&s.setAttribute("variant",n)}}onDismiss(){this.dispatchEvent(new CustomEvent(pe,{bubbles:!0,composed:!0}))}render(){let e=this.tone==="warning"?"status":"alert";return T`<div class="alert" role=${e} part="alert">${this.renderContent()}</div>`}renderContent(){return this.message?T`
      <div class="body">
        <div class="message">${this.message}</div>
        ${this.renderDetails()}
      </div>
      <slot name="action" @slotchange=${this.syncActionTone}></slot>
      ${this.renderDismiss()}
    `:I}renderDetails(){return this.details?T`<div class="details">${this.details}</div>`:I}renderDismiss(){return this.dismissible?T`<button type="button" class="dismiss" @click=${this.onDismiss}>Dismiss</button>`:I}};J.styles=U`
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
  `,m([xe({type:String})],J.prototype,"message",2),m([xe({type:String})],J.prototype,"details",2),m([xe({type:Boolean})],J.prototype,"dismissible",2),m([xe({type:String,reflect:!0})],J.prototype,"tone",2),J=m([lo("agys-alert")],J);var At=1e3,co=3e4,Ke=window.location.href;function Lt(i){return typeof i=="object"&&i!==null&&!Array.isArray(i)}function uo(i){return Lt(i)?Lt(i.state):!1}function Nt(i,t){let e=null,n=!1;function o(l,c){let d=new URL(l,Ke);for(let[p,h]of Object.entries(c))d.searchParams.set(p,h);let u=t?.();return u&&d.searchParams.set("conversationId",u),d.href}async function r(){if(!n){n=!0;try{for(;e!=null;){let l=e;e=null;try{await i(l)}catch(c){console.error("[Sidecar UI] Error applying state update:",c)}}}finally{n=!1}}}let s=At;function a(){let l=new URLSearchParams(window.location.search).get("token"),c=new EventSource(o(`.${Mt}`,l?{token:l}:{})),d=!1;c.onopen=()=>{s=At},c.onmessage=u=>{let p;try{p=JSON.parse(u.data)}catch(h){console.error("[Sidecar UI] Error parsing SSE state event:",h);return}uo(p)&&(e={...p.state},r())},c.onerror=()=>{!d&&c.readyState===EventSource.CLOSED&&(d=!0,c.close(),console.warn(`[Sidecar UI] SSE connection lost, retrying in ${s}ms`),setTimeout(()=>{s=Math.min(s*2,co),a()},s))}}a()}async function $t(i){let t=await ie(new URL(`.${Tt}`,Ke).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(i)});if(t&&!t.ok)throw new Error(`Failed to post state: HTTP ${t.status}`)}async function It(i,t){let e=t?{message:i,conversationId:t}:{message:i},n=await ie(new URL(`.${_t}`,Ke).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(e)});if(n&&!n.ok)throw new Error(`Failed to notify agent: HTTP ${n.status}`)}function je(i){return(i.r&255)<<16|(i.g&255)<<8|i.b&255}var po=.4;function ho(i){let t=e=>{let n=e/255;return n<=.03928?n/12.92:((n+.055)/1.055)**2.4};return .2126*t(i.r)+.7152*t(i.g)+.0722*t(i.b)}function Se(){if(typeof document<"u"){let i=document.documentElement,t=ke(getComputedStyle(i).getPropertyValue("--background"));if(t)return ho(t)<po;if(i.classList.contains("dark")||i.getAttribute("data-theme")==="dark")return!0;if(i.classList.contains("light")||i.getAttribute("data-theme")==="light")return!1}return typeof window<"u"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}function ke(i){if(!i)return null;let t=i.trim(),e=t.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(e)return{r:+`0x${e[1]}`,g:+`0x${e[2]}`,b:+`0x${e[3]}`,a:Math.round(+`0x${e[4]}`/255*100)/100};let n=t.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(n)return{r:+`0x${n[1]}`,g:+`0x${n[2]}`,b:+`0x${n[3]}`};let o=t.match(/^#?([a-f\d])([a-f\d])([a-f\d])([a-f\d])$/i);if(o)return{r:+`0x${o[1]}${o[1]}`,g:+`0x${o[2]}${o[2]}`,b:+`0x${o[3]}${o[3]}`,a:Math.round(+`0x${o[4]}${o[4]}`/255*100)/100};let r=t.match(/^#?([a-f\d])([a-f\d])([a-f\d])$/i);if(r)return{r:+`0x${r[1]}${r[1]}`,g:+`0x${r[2]}${r[2]}`,b:+`0x${r[3]}${r[3]}`};let s=t.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+(?:\.\d+)?|\.\d+))?\s*\)$/i);if(s){let a={r:Number(s[1]),g:Number(s[2]),b:Number(s[3])};return s[4]!==void 0&&(a.a=Number(s[4])),a}return mo(t)}function mo(i){if(typeof document>"u"||typeof CSS>"u"||!CSS.supports("color",i))return null;let t=document.createElement("canvas");t.width=1,t.height=1;let e=t.getContext("2d",{willReadFrequently:!0});if(!e)return null;e.fillStyle=i,e.fillRect(0,0,1,1);let[n,o,r,s]=e.getImageData(0,0,1,1).data;return{r:n,g:o,b:r,a:s/255}}function Ht(i){i.toggleAttribute("data-follow-host",!0),i.dataset.theme=Se()?"dark":"light"}var go={r:16,g:16,b:16},fo={r:250,g:250,b:250};function re(i=go,t=fo){if(typeof document<"u"){let e=getComputedStyle(document.documentElement),n=e.getPropertyValue("--background").trim()||e.getPropertyValue("--canvas-bg").trim()||e.getPropertyValue("--card").trim();if(n){let o=ke(n);if(o)return o}}return Se()?i:t}function We(i){let t=getComputedStyle(i),e=ke(t.backgroundColor),n=ke(t.color)??{r:0,g:0,b:0};return{background:Ot(e&&e.a!==0?e:re()),ink:Ot(n)}}function Ot(i){return{r:i.r,g:i.g,b:i.b}}function bo(i){let t=null,e=null,n=null,o=null,r=()=>{o===null&&(typeof requestAnimationFrame<"u"?o=requestAnimationFrame(()=>{o=null,i(Se(),re())}):i(Se(),re()))};return typeof window<"u"&&window.matchMedia&&(t=window.matchMedia("(prefers-color-scheme: dark)"),e=()=>r(),t.addEventListener("change",e)),typeof MutationObserver<"u"&&typeof document<"u"&&(n=new MutationObserver(()=>r()),n.observe(document.documentElement,{attributes:!0,attributeFilter:["class","data-theme","style"]})),()=>{o!==null&&typeof cancelAnimationFrame<"u"&&(cancelAnimationFrame(o),o=null),t&&e&&(t.removeEventListener("change",e),t=null,e=null),n&&(n.disconnect(),n=null)}}function Ge(i,t){return Ht(i),bo(()=>{Ht(i),t?.()})}function Ye(i,t={}){let{canvasId:e="canvas",overlayId:n="ui-overlay",logPrefix:o="Sidecar"}=t,r=document.getElementById(e);if(!r)throw new Error(`Missing canvas container element (#${e}) in ui.html`);let s=r,a=s.querySelector(".canvas-placeholder"),l=ze("div","viewer-host");s.appendChild(l);let c=document.getElementById(n);if(!c)throw new Error(`Missing overlay container element (#${n}) in ui.html`);let d=c,u=document.createElement("agys-alert");u.dismissible=!0,d.replaceChildren(u);function p(y,w=""){u.message=y,u.details=w}function h(){u.message="",u.details=""}u.addEventListener(pe,h),s.addEventListener(K.TYPE,y=>{y instanceof K&&y.errorMessage&&p(y.errorMessage,y.details)});function g(y){return JSON.stringify(Object.keys(y).sort().map(w=>[w,y[w]]))}let b=null,f=null,S=null,R=window.location.href;async function C(y){let w=v.getConversationId(),E=w&&y.conversationId==null?{...y,conversationId:w}:y;await $t(E)}function M(y){It(y,v.getConversationId()||void 0).catch(w=>{console.warn(`[${o}] Failed to notify agent:`,w)})}let v={getConversationId:()=>{let y=window.sidecar&&window.sidecar.conversationId||"";if(y)return y;let w=new URLSearchParams(window.location.search);return w.get("conversationId")||w.get("convId")||""},baseUrl:R,postState:C,notify:M};function k(){if(b)return Promise.resolve(b);if(f)return f;l.replaceChildren(),S=null;let y=i.factory(v);return f=y.init(l).then(()=>(b=y,y),w=>{let E=w instanceof Error?w.message:String(w);return console.error(`[${o}] Viewer init failed:`,w),p("Viewer initialisation failed",E),M(`${o}: viewer initialisation failed: ${E}`),null}).finally(()=>{f=null,a?.remove()}),f}async function P(y){let w=await k();if(!w)return;try{w.stateUpdated?.(y)}catch(D){console.error(`[${o}] Viewer stateUpdated failed:`,D)}let E=w.getStateKey?.(y)??g(y);if(E===S)return;h();let x;try{x=await w.reconcile(y,v)}catch(D){let Y=D instanceof Error?D.message:String(D);console.error(`[${o}] Reconciliation error:`,D),p(Y,D instanceof Error?D.stack:void 0),x={status:"failed",message:Y}}x.status==="rendered"?S=E:(S=null,M(`${o}: ${x.message}`))}Ge(document.body,()=>{try{b?.themeChanged?.()}catch(y){console.error(`[${o}] Viewer themeChanged failed:`,y)}}),window.__sidecarReady=!0,k(),Nt(P,v.getConversationId),console.log(`[${o}] Viewer runner initialised.`)}function Je(i,t,e=15e3){if(t())return Promise.resolve();let n=document.getElementById(i);return n instanceof HTMLScriptElement?new Promise((o,r)=>{let s=window.setTimeout(()=>{r(new Error(`Timed out after ${e}ms waiting for <script id="${i}">.`))},e);n.addEventListener("load",()=>{window.clearTimeout(s),o()},{once:!0}),n.addEventListener("error",()=>{window.clearTimeout(s),r(new Error(`Failed to load ${n.src||`<script id="${i}">`}.`))},{once:!0})}):Promise.reject(new Error(`Missing <script id="${i}"> in ui.html.`))}var Xe="data";var Re=class{constructor(t){this.options=t}options;mounted=[];definitions=[];failedToStart=new Map;reported=new Map;listeners=null;draws=Promise.resolve();drawQueued=!1;fresh=!1;get modules(){return this.mounted}get hasModules(){return this.mounted.length>0}mount(t){this.destroy(),this.definitions=t,this.listeners=new AbortController;for(let e of t){let n=this.start(e,this.listeners.signal);n&&this.mounted.push(n)}}observe(t){if(this.options.isSettled()){this.restartFailed();for(let{name:e,module:n}of[...this.mounted])try{n.observe?.(t),this.worked(e,"observe")}catch(o){this.threw(e,"observe",o)}this.requestDraw()}}broadcast(t,e){let n=[];for(let o of[...this.mounted]){let r=this.collectEventPatch(o,{type:t,detail:e});r&&n.push(r)}if(n.length!==0){for(let o of n)this.options.applyPatch(o);this.observe(this.options.getState())}}redraw(){this.fresh=!0,this.options.isSettled()&&this.requestDraw()}drawsDone(){return this.draws}destroy(){this.fresh=!1,this.listeners?.abort(),this.listeners=null;let t=this.mounted;this.mounted=[],this.definitions=[],this.failedToStart.clear(),this.reported.clear();for(let{name:e,module:n}of t)try{n.destroy?.()}catch(o){this.warn(`module ${e} failed in destroy:`,o)}}restartFailed(){if(!this.listeners)return;let t=e=>this.definitions.findIndex(n=>n.name===e.name);for(let e of[...this.failedToStart.values()]){let n=this.start(e,this.listeners.signal);n&&(this.mounted=[...this.mounted,n].sort((o,r)=>t(o)-t(r)))}}start(t,e){let{name:n,create:o}=t;this.failedToStart.delete(n);try{let r=o(this.options.context);if(!r)return this.reported.delete(n),null;let s={name:n,module:r};for(let a of r.views??[])for(let l of a.events??[])a.element.addEventListener(l,c=>{this.sendEvent(s,{type:l,detail:c.detail})},{signal:e});this.reported.delete(n);try{this.options.onModuleStarted?.(s)}catch(a){this.warn(`onModuleStarted failed for module ${n}:`,a)}return s}catch(r){return this.failedToStart.set(n,t),this.threw(n,"create",r),null}}collectEventPatch(t,e){let n=null;try{n=t.module.onEvent?.(e,this.options.getState())??null,this.worked(t.name,"event")}catch(o){this.threw(t.name,"event",o)}return n?.data?{[Xe]:{[t.name]:n.data}}:null}sendEvent(t,e){let n=this.collectEventPatch(t,e);n&&(this.options.applyPatch(n),this.observe(this.options.getState()))}requestDraw(){let t=this.options.drawModule;if(!t||this.drawQueued||!this.hasModules)return;this.drawQueued=!0;let e=this.listeners?.signal;this.draws=this.draws.then(async()=>{if(this.drawQueued=!1,e?.aborted||!this.options.isSettled())return;let n=this.fresh;this.fresh=!1;let o=this.options.getState();for(let{name:r,module:s}of[...this.mounted]){if(e?.aborted)return;if(s.draw)try{if(await t(r,s,o,n),e?.aborted)return;this.worked(r,"draw")}catch(a){if(e?.aborted)return;this.threw(r,"draw",a)}}})}worked(t,e){this.reported.get(t)?.delete(e)}threw(t,e,n){this.warn(`module ${t} failed in ${e}:`,n);let o=this.reported.get(t)??new Set;if(!o.has(e)){o.add(e),this.reported.set(t,o);try{this.options.onModuleError?.(t,e,n)}catch(r){this.warn("could not report a module failure:",r)}}}warn(t,e){console.warn(`${this.options.logPrefix} ${t}`,e)}};var yo=.95;function Dt(i,t){let e=i[0]-t[0],n=i[1]-t[1],o=i[2]-t[2];return Math.sqrt(e*e+n*n+o*o)}function qt(i,t,e){if(!(t.radius>0)||!(e>0))return null;let n=t.radius+Dt(i.target,t.center);return i.radius>=n*(1-.001)||Dt(i.position,i.target)<e*yo?null:n}function Ft(i){let t=i>>16&255,e=i>>8&255,n=i&255;return`#${t.toString(16).padStart(2,"0")}${e.toString(16).padStart(2,"0")}${n.toString(16).padStart(2,"0")}`}function he(i){let t=new Map;for(let n of i){let o=n.color.toLowerCase(),r=t.get(o);r||(r=new Map,t.set(o,r));for(let s of n.residues){let a=(s.chain||"").toUpperCase(),l=[Math.min(s.start,s.end),Math.max(s.start,s.end)],c=r.get(a);c?c.push(l):r.set(a,[l])}}let e=[];for(let n of[...t.keys()].sort()){let o=t.get(n),r=[];for(let s of[...o.keys()].sort()){let a=o.get(s);a.sort((d,u)=>d[0]-u[0]||d[1]-u[1]);let[l,c]=a[0];for(let d=1;d<a.length;d++){let[u,p]=a[d];u<=c+1?c=Math.max(c,p):(r.push({chain:s||void 0,start:l,end:c}),l=u,c=p)}r.push({chain:s||void 0,start:l,end:c})}r.length>0&&e.push({residues:r,color:n})}return e}function me(i){return he(i.map(t=>({color:t.color,residues:t.residues.map(e=>({...e,chain:(e.chain||"A").toUpperCase()}))})))}function Ut(i){let t=[];for(let e of i)for(let n of me([e]))t=Ee(t,n);return t}function Ce(i,t){if(t.length===0||i.length===0)return he(i);let e=new Map;for(let o of t){let r=(o.chain||"").toUpperCase(),s=[Math.min(o.start,o.end),Math.max(o.start,o.end)],a=e.get(r);a?a.push(s):e.set(r,[s])}let n=[];for(let o of i){let r=[];for(let s of o.residues){let a=(s.chain||"").toUpperCase(),l=e.get(a),c=[[Math.min(s.start,s.end),Math.max(s.start,s.end)]];if(l)for(let[d,u]of l){let p=[];for(let[h,g]of c)u<h||d>g?p.push([h,g]):(d>h&&p.push([h,d-1]),u<g&&p.push([u+1,g]));if(c=p,c.length===0)break}for(let[d,u]of c)r.push({chain:s.chain,start:d,end:u})}r.length>0&&n.push({color:o.color,residues:r})}return he(n)}function Ee(i,t){return he([...Ce(i,t.residues),t])}function Vt(i,t){let e=[];for(let n of i){let o=(n.chain||"").toUpperCase(),r=Math.min(n.start,n.end),s=Math.max(n.start,n.end);for(let a of t){if((a.chain||"").toUpperCase()!==o)continue;let l=Math.max(r,Math.min(a.start,a.end)),c=Math.min(s,Math.max(a.start,a.end));l<=c&&e.push({chain:n.chain,start:l,end:c})}}return e}function Bt(i,t,e){let n=he(i),o=[];for(let r of t){let s=r.color.toLowerCase();for(let a of n)a.color===s&&o.push(...Vt(a.residues,r.residues))}if(o.length===0)return n;n=Ce(n,o);for(let r of e){let s=Vt(r.residues,o);s.length>0&&(n=Ee(n,{color:r.color.toLowerCase(),residues:s}))}return n}var zt=new Map([["water",["water","ion","ions","solvent","hoh"]],["carbohydrate",["carb","carbohydrate","sugar","branch","branched","snfg","glycan","saccharide"]],["ligand",["ligand","ligands","het","hetatm","non-standard"]],["sidechain",["sidechain","side-chain","side_chain"]]]);function vo(i){return i.replace(/https?:\/\/[^\s]+/gi,"").replace(/\?[^\s]+/gi,"")}function Kt(i){let t=i.key||"",e=i.cell?.obj?.label||"",n=i.cell?.transform?.params?.label||i.cell?.params?.values?.label||"",o=typeof i.cell?.obj?.description=="string"?vo(i.cell.obj.description):"",r=i.cell?.obj?.data?.type?.name||"",s=Array.isArray(i.cell?.obj?.tags)?i.cell.obj.tags.join(" "):"";return`${t} ${e} ${n} ${o} ${r} ${s}`.toLowerCase()}function ge(i){let t=Kt(i);for(let[e,n]of zt.entries())if(n.some(o=>new RegExp(`\\b${o}\\b`,"i").test(t)))return e;return null}function Ze(i){let t=ge(i);return t===null||t==="sidechain"}function jt(i){return ge(i)===null}var wo="carbohydrate",Wt="carbohydrate-symbol";function Qe(i){return ge(i)==="carbohydrate"}async function Gt(i,t,e){if(!i)return!1;let n=i?.managers?.structure?.hierarchy?.current?.structures;if(!n||n.length===0)return!1;let r={water:"ball-and-stick",carbohydrate:wo,ligand:"ball-and-stick",sidechain:"ball-and-stick"}[t]||"ball-and-stick",s=l=>ge(l)===t,a=async()=>{for(let l of n){let d=(l.components||[]).filter(u=>s(u));if(d.length>0)try{if(e){await i.managers.structure.hierarchy.toggleVisibility(d,"show");for(let u of d)(!u.representations||u.representations.length===0)&&await i.builders.structure.representation.addRepresentation(u.cell,{type:r})}else{await i.managers.structure.hierarchy.toggleVisibility(d,"hide");try{await i.managers.structure.component.removeRepresentations(d)}catch{}}}catch(u){console.warn(`[MolstarControls] Failed to toggle visibility for ${t}:`,u)}if(e){if(e&&d.length===0)try{let u=t;t==="carbohydrate"&&(u="carbohydrate");let p=await i.builders.structure.tryCreateComponentStatic(l.cell,u,t.charAt(0).toUpperCase()+t.slice(1));p?.cell&&await i.builders.structure.representation.addRepresentation(p.cell,{type:r})}catch(u){console.warn(`[MolstarControls] Failed to create component for ${t}:`,u)}}else{let p=[...l.representations||[],...l.genericRepresentations||[]].filter(h=>{let g=Kt(h);return(zt.get(t)||[]).some(f=>new RegExp(`\\b${f}\\b`,"i").test(g))});if(p.length>0)try{await i.managers.structure.hierarchy.toggleVisibility(p,"hide"),await i.managers.structure.component.removeRepresentations(p)}catch{}}}};try{return i.dataTransaction?await i.dataTransaction(a):await a(),!0}catch(l){return console.warn(`[MolstarControls] Error during component transaction for ${t}:`,l),!1}}function Yt(i){let t={water:!1,carbohydrate:!1,ligand:!1,sidechain:!1},e=i?.managers?.structure?.hierarchy?.current?.structures;if(!e||e.length===0)return t;for(let n of e){let o=[...n.components||[],...n.representations||[],...n.genericRepresentations||[]];for(let r of o){let s=ge(r);s&&(t[s]=!0)}}return t}function xo(i){let t=i?.ma_qa_metric_local,e=t?.metric_value,n=Number(t?._rowCount??0);if(!t||!e||typeof e.value!="function"||n<=0)return[];let o=null,r=i?.ma_qa_metric,s=Number(r?._rowCount??0);if(r&&s>0&&typeof r.id?.value=="function"){o=new Set;for(let c=0;c<s;c++){let d=Number(r.id.value(c)),u=String(r.type?.value?.(c)??"").toLowerCase(),p=String(r.name?.value?.(c)??"").toLowerCase(),h=String(r.mode?.value?.(c)??"").toLowerCase();(u.includes("plddt")||p.includes("plddt"))&&(!h||h==="local")&&o.add(d)}if(o.size===0)return[]}let a=t.metric_id,l=[];for(let c=0;c<n;c++){if(o&&typeof a?.value=="function"&&!o.has(Number(a.value(c))))continue;let d=Number(e.value(c));Number.isFinite(d)&&d>=0&&d<=100&&l.push(d)}return l}function So(i){let t=i?.exptl,e=Number(t?._rowCount??0);if(!t||e<=0||typeof t.method?.value!="function")return!1;for(let n=0;n<e;n++){let o=String(t.method.value(n)??"").trim().toUpperCase();if(o&&!o.includes("THEORETICAL")&&!o.includes("PREDICT")&&!o.includes("MODEL"))return!0}return!1}function tt(i){let t=i?.sourceData?.data?.db;if(So(t))return[];let e=xo(t);if(e.length>0)return e;let n=i?.atomicHierarchy?.residueAtomSegments?.offsets,o=i?.atomicConformation?.B_iso_or_equiv,r=t?.atom_site?.group_PDB;if(!n||n.length<=1||!o||typeof o.value!="function")return[];let s=[],a=1/0,l=0,c=0,d=0;for(let p=0;p<n.length-1;p++){let h=n[p],g=n[p+1];if(r&&typeof r.value=="function"&&r.value(h)==="HETATM")continue;let b=Number(o.value(h));if(!(!Number.isFinite(b)||b<0)){if(g-h>1){c++;let f=!0;for(let S=h+1;S<g;S++)if(Number(o.value(S))!==b){f=!1;break}f&&d++}s.push(b),b<a&&(a=b),b>l&&(l=b)}}return c>0&&d/c>=.9&&l>a&&l>1&&l<=100?s:[]}function Xt(i,t){let e=i?.atomicHierarchy,n=e?.residueAtomSegments?.offsets,o=e?.residues?.auth_seq_id??e?.residues?.label_seq_id,r=e?.chainAtomSegments;if(!n||n.length<=1||!o||!r)return!1;let s=r.index,a=r.offsets;if(!s&&(!a||a.length<=1))return!1;let l=i?.sourceData?.data?.db?.atom_site?.group_PDB,c=p=>{if(s){let h=typeof s.value=="function"?s.value(p):s[p];return typeof h=="number"?h:void 0}for(let h=0;h<a.length-1;h++)if(a[h]<=p&&p<a[h+1])return h},d,u=0;for(let p=0;p<n.length-1;p++){let h=n[p];if(l&&typeof l.value=="function"&&l.value(h)==="HETATM")continue;let g=c(h);if(g===void 0)return!1;if(d===void 0)d=g;else if(g!==d)return!1;let b=typeof o.value=="function"?o.value(p):o[p];if(u++,Number(b)!==u)return!1}return u===t}function ko(i){if(i.length===0)return null;let t=0,e=0,n=0,o=0,r=0;for(let a of i)t+=a,a>90?e++:a>=70?n++:a>=50?o++:r++;let s=i.length;return{globalPlddt:t/s,veryHighPct:e/s*100,confidentPct:n/s*100,lowPct:o/s*100,veryLowPct:r/s*100}}function Ro(i){let t=i?.managers?.structure?.hierarchy?.current?.structures,e=[];for(let n of t||[])for(let o of n.cell?.obj?.data?.models||[])e.push(...tt(o));return e}async function Jt(i,t){if(!i)return!1;try{let e=i.managers?.structure?.hierarchy?.current?.structures;if(!e||e.length===0)return!1;for(let n of e){let o=n.components||[],r=o.filter(Ze),s=o.filter(Qe),a=o.filter(c=>!Ze(c)&&!Qe(c)),l=r.length>0?r:o;await et(i,l,t),await et(i,a,"element-symbol"),await et(i,s,Wt)}return!0}catch(e){return console.warn(`[BiomolecularViewer] Error applying ${t} color:`,e),!1}}async function et(i,t,e){if(t.length!==0)try{await i.managers.structure.component.updateRepresentationsTheme(t,{color:e})}catch(n){console.warn(`[BiomolecularViewer] updateRepresentationsTheme ${e} failed:`,n)}}var Pe="plddt-confidence",Me=class{constructor(t){this.host=t}host;legendVisible=!1;metrics=void 0;get plugin(){return this.host.getViewer()?.plugin}invalidate(){this.metrics=void 0}getMetrics(){return this.metrics===void 0&&(this.metrics=ko(Ro(this.plugin))),this.metrics}hasConfidence(){return this.getMetrics()!==null}shouldColorByConfidence(){return this.hasConfidence()&&this.legendVisible}resolveForLoadedStructure(){return this.legendVisible=this.shouldColorByConfidence(),this.legendVisible}setGlobalTheme(t){let e=this.host.getViewer();e?.initParams&&(e.initParams.alphafoldView=t);let n=e?.plugin?.config?.items;if(n)for(let o of n.values())o&&typeof o=="object"&&o.theme&&"globalName"in o.theme&&(o.theme.globalName=t?Pe:void 0)}applyColoring(){return this.shouldColorByConfidence()?this.applyConfidenceColor():this.applyDefaultColor()}applyConfidenceColor(){return this.setGlobalTheme(!0),Jt(this.plugin,Pe)}applyDefaultColor(){return this.setGlobalTheme(!1),Jt(this.plugin,"default")}ensureControls(){this.updateLegend()}async toggleLegend(){await this.setLegendVisible(!this.legendVisible)}async setLegendVisible(t){this.legendVisible=t,this.updateLegend(),await this.host.onLegendToggled()}updateLegend(){let t=this.host.getPanel();if(!t)return;this.host.mountControls();let e=this.host.isMounted()&&this.hasConfidence();t.plddtAvailable=e,t.plddtMetrics=e?this.getMetrics():null,t.plddtColoring=this.legendVisible}};function Te(i){if(!i)return null;let t=i.start_residue_number??i.residue_number;if(t!=null&&t!==""){let s=Number(t),a=i.end_residue_number??t,l=Number(a);if(!isNaN(s)&&!isNaN(l))return{start:s,end:l}}if(!i.region)return{start:1,end:1};let e=i.region.replace(/\(Atom.*?\)/gi,"").trim(),n=e.match(/(\d+)\s*$/);if(n){let s=Number(n[1]);return{start:s,end:s}}let o=e.match(/\d+/g);if(!o||o.length===0)return{start:1,end:1};let r=Number(o[o.length-1]);return{start:r,end:r}}var ne="#ff4fa8";var Co=/^#(?:[0-9a-f]{3}|[0-9a-f]{6})$/i;function N(i){return typeof i=="object"&&i!==null&&!Array.isArray(i)}function O(i){if(typeof i!="string")return;let t=i.trim().toLowerCase();if(Co.test(t))return t.length===4?`#${t[1]}${t[1]}${t[2]}${t[2]}${t[3]}${t[3]}`:t}function Zt(i){return(typeof i=="string"?i.trim().toUpperCase():"")||void 0}function Qt(i,t){return{chain:i,start:t.start,end:t.end,...t.startName?{startName:t.startName}:{},...t.endName?{endName:t.endName}:{}}}function _(i){let t=new Map;for(let n of i){if(!N(n))continue;let o=Math.trunc(Number(n.start)),r=Math.trunc(Number(n.end??n.start));if(!Number.isFinite(o)||!Number.isFinite(r))continue;let s=n.chain,a=(typeof s=="string"&&s.trim()?s.trim():"A").toUpperCase(),l=Zt(n.startName),c=Zt(n.endName);o>r&&([l,c]=[c,l]);let d={start:Math.min(o,r),end:Math.max(o,r),startName:l,endName:c},u=t.get(a);u?u.push(d):t.set(a,[d])}let e=[];for(let n of[...t.keys()].sort()){let o=t.get(n);o.sort((s,a)=>s.start-a.start||s.end-a.end);let r={...o[0]};for(let s=1;s<o.length;s++){let a=o[s];a.start<=r.end+1?(a.start===r.start&&!r.startName&&(r.startName=a.startName),a.end>r.end?(r.end=a.end,r.endName=a.endName):a.end===r.end&&(r.endName||(r.endName=a.endName))):(e.push(Qt(n,r)),r={...a})}e.push(Qt(n,r))}return e}function ln(i,t,e){let{startName:n,endName:o,...r}=i;return{...r,start:t,end:e,...n&&t===i.start?{startName:n}:{},...o&&e===i.end?{endName:o}:{}}}function H(i){return(i.chain||"A").toUpperCase()}function en(i){let t=i.auth_asym_id;return(typeof t=="string"?t.trim().toUpperCase():"")||void 0}function Eo(i){if(!N(i))return null;let t=i.startResidue;if(!N(t))return null;let e=N(i.endResidue)?i.endResidue:t,n=en(t),o=en(e);return n&&o&&n!==o?null:{chain:n??o,start:t.auth_seq_id,end:e.auth_seq_id,startName:t.auth_comp_id,endName:e.auth_comp_id}}function Po(i){let t=[];for(let e of i){let n=Eo(e);n&&t.push(n)}return _(t)}function Mo(i,t){let e=H(i),n=(o,r)=>{let s=t?.(e,o)??r;return{auth_seq_id:o,...s?{auth_comp_id:s}:{},auth_asym_id:e}};return{startResidue:n(i.start,i.startName),endResidue:n(i.end,i.endName)}}function ot(i,t){return i.map(e=>Mo(e,t))}function j(i){if(!Array.isArray(i))return[];let t=new Set;for(let e of i){if(typeof e!="string")continue;let n=e.trim().toUpperCase();n&&t.add(n)}return[...t].sort()}function _e(i){let t=new Set(i.residues.map(H));return j(i.chains).filter(e=>!t.has(e))}function tn(i,t){return JSON.stringify(_(i).filter(e=>e.chain===t).map(e=>[e.start,e.end]))}function To(i,t,e){return j(i).filter(n=>tn(t,n)===tn(e,n))}function W(i){return i.length>0?{chains:[...i]}:{}}function fe(i){let t=_(i.residues),e=j(i.chains),n=new Set(e),o=[],r=new Map;for(let s of t){let a=H(s);if(!n.has(a)){o.push({ranges:[s]});continue}let l=r.get(a);if(l)l.ranges.push(s);else{let c={chain:a,ranges:[s]};r.set(a,c),o.push(c)}}for(let s of e)r.has(s)||o.push({chain:s,ranges:[]});return o}function Ae(i,t=hn){return i.chain?`Chain ${i.chain}`:t(i.ranges[0])}function cn(i,t){let e=sn(i),n=[];for(let o of new Set(_(i).map(H))){let r=t(o);if(!r||r.length===0)continue;let s=sn(r);s.size>0&&[...s].every(a=>e.has(a))&&n.push(o)}return n.sort()}function dn(i){return i.some(t=>_e(t).length>0)}function un(i,t){let e=!1,n=[];for(let o of i){let r=new Map;for(let d of _e(o)){let u=t(d);u&&r.set(d,u)}if(r.size===0){n.push(o);continue}e=!0;let s=_([...r].flatMap(([d,u])=>u.map(p=>({...p,chain:d})))),a=new Set(s.map(H)),l=j(o.chains).filter(d=>!r.has(d)||a.has(d)),c=_([...o.residues,...s]);c.length===0&&l.length===0||n.push({id:o.id,...o.label?{label:o.label}:{},...o.color?{color:o.color}:{},residues:c,...W(l)})}return e?n:i}function it(i,t=1){let e=Math.max(1,t);for(let o of i){let r=/^s(\d+)$/.exec(o);r&&(e=Math.max(e,Number(r[1])+1))}let n=`s${e}`;return i.add(n),n}function nt(i){let t=/^s(\d+)$/.exec(i);return t?Number(t[1]):0}function rt(i,t){let e=_(t)[0];if(!e)return ne;for(let n=i.length-1;n>=0;n--){let o=i[n];if(o.label)continue;let r=O(o.color);if(!r)continue;if(_(o.residues).some(a=>a.chain===e.chain&&a.start<=e.start&&e.start<=a.end))return r}return ne}function _o(i,t=1){if(!N(i))return[];let e=[];for(let[n,o]of Object.entries(i)){if(!N(o))continue;let r=Array.isArray(o.residues)?o.residues:[];e.push({...o,id:n,residues:Po(r)})}return pn(e,t)}function pn(i,t){let e=[];for(let r of i){if(!N(r))continue;let s=_(Array.isArray(r.residues)?r.residues:[]),a=j(r.chains);if(s.length===0&&a.length===0)continue;let l=typeof r.label=="string"?r.label.trim():"",c=O(r.color);if(!l&&!c)continue;let d=r.id,u=typeof d=="string"?d.trim():"";e.push({...u?{id:u}:{},...l?{label:l}:{},...c?{color:c}:{},residues:s,...W(a)})}for(let r of e)r.label&&!r.color&&(r.color=rt(e,r.residues));let n=new Set,o=e.map(r=>r.id&&!n.has(r.id)?(n.add(r.id),!0):!1);return e.map((r,s)=>({id:o[s]?r.id:it(n,t),...r.label?{label:r.label}:{},...r.color?{color:r.color}:{},residues:r.residues,...W(r.chains??[])}))}function se(i){let t=i.ranges;return Array.isArray(t)?_(t):[]}function Le(i){return i.color??ne}function hn(i){let t=i.chain||"A";return i.start===i.end?`${t} ${i.start}`:`${t} ${i.start}\u2013${i.end}`}function mn(i,t=1){if(i.length===0)return"";let e=i.slice(0,Math.max(1,t)).map(hn),n=i.length-e.length;return n>0?`${e.join(", ")} +${n} more`:e.join(", ")}function z(i){return!!i.label}function st(i){return i.filter(z)}function gn(i){return i.filter(t=>!z(t))}function Ne(i,t=1){let e=new Set;for(let n of i)typeof n.id=="string"&&e.add(n.id);return it(e,t)}var Ao=["style","components","selections","annotations","confidence"],$e={waters:!1,sugars:!1,ligands:!0,sidechains:!1};function X(i){let t=s=>{let a=i[s];return typeof a=="string"?a.trim():""},e=t("id"),n=t("path"),o=t("filename"),r=fn(i);return r==="workspace"?n||o||e:r==="artifact"?o||n||e:(e||t("uniprot_id")||n||o).toUpperCase()}function fn(i){let t=i.source,e=typeof t=="string"?t.toLowerCase():"";if(e)return e;let n=o=>typeof i[o]=="string"&&i[o].trim()!=="";return n("url")?"url":n("filename")?"artifact":"workspace"}function be(i,t){if(!N(t))return t;let e=N(i)?{...i}:{};for(let[n,o]of Object.entries(t))if(!(n==="__proto__"||n==="constructor"||n==="prototype"))if(o===null)delete e[n];else{let r=Object.hasOwn(e,n)?e[n]:void 0;e[n]=be(r,o)}return e}function at(i,t){let e=i.structures,n=N(e)&&Object.hasOwn(e,t)?e[t]:void 0;return N(n)?n:null}function Ie(i,t=X(i)){return at(i,t)??{}}function Lo(i){return N(i)?Object.keys(i).reduce((t,e)=>Math.max(t,nt(e)),0):0}function lt(i,t=X(i)){let e=i.nextSelectionId,n=typeof e=="number"&&Number.isInteger(e)&&e>0?e:1,o=i.structures;if(N(o))for(let[r,s]of Object.entries(o))r===t||!N(s)||(n=Math.max(n,Lo(s.selections)+1));return n}function ct(i,t=X(i)){return _o(Ie(i,t).selections,lt(i,t))}function No(i){let t=$e;return Object.entries(i).every(([e,n])=>{switch(e){case"selections":return!N(n)||Object.keys(n).length===0;case"style":return n==="cartoon";case"components":return N(n)&&Object.entries(n).every(([o,r])=>o in t&&t[o]===r);case"annotations":return n===!1;case"confidence":return n===!0;default:return!1}})}function bn(i){return i===null?!1:N(i)?Object.values(i).some(bn):!0}function yn(i,t,e=X(i)){let n={},o={};for(let[a,l]of Object.entries(t))Ao.includes(a)?o[a]=l:n[a]=l;let r=at(i,e),s=be(r??{},o);return No(s)?r?n.structures={[e]:null}:bn(o)&&(n.structures={[e]:o}):r?Object.keys(o).length>0&&(n.structures={[e]:o}):n.structures={[e]:s},n}function vn(i,t,e=Io){let n=be(i,t),o=X(n);return o===X(i)?{...t}:{...t,activeSelection:null,...$o(i,n,o,e)}}function $o(i,t,e,n){if(!e||fn(t)!=="workspace"||at(i,e))return{};let o=i.structures;if(!N(o))return{};for(let[r,s]of Object.entries(o))if(r!==e&&N(s)&&n(r,e))return{structures:{[r]:null,[e]:s}};return{}}function He(i){return i.trim().replace(/\\/g,"/").replace(/\/{2,}/g,"/").replace(/^(\.\/)+/,"")}function Io(i,t){let e=He(i);return!e||!t?!1:e===t||/^(\/|[A-Za-z]:\/)/.test(e)&&e.endsWith("/"+t)}function nn(i,t){return{...i.label?{label:i.label}:{},...i.color?{color:i.color}:{},residues:ot(i.residues,t),...W(i.chains??[])}}function wn(i,t=[],e=1,n){let o=new Map;for(let l of t)o.set(l.id,nn(l,n));let r={},s=Math.max(1,e);for(let l of i){s=Math.max(s,nt(l.id)+1);let c=nn(l,n),d=o.get(l.id);JSON.stringify(d)!==JSON.stringify(c)&&(d?.chains&&!c.chains&&(c.chains=null),r[l.id]=c)}let a=new Set(i.map(l=>l.id));for(let l of t)s=Math.max(s,nt(l.id)+1),a.has(l.id)||(r[l.id]=null);return{selections:r,...s>e?{nextSelectionId:s}:{}}}function dt(i,t,e,n=1){let o=l=>t==="labelled"===z(l),r=new Map;for(let l of e)r.has(l.id)||r.set(l.id,l);let s=new Set,a=[];for(let l of i){if(!o(l)){a.push(l);continue}let c=r.get(l.id);c&&!s.has(l.id)&&(a.push(c),s.add(l.id))}for(let l of e)s.has(l.id)||(a.push(l),s.add(l.id));return pn(a,n)}function Oe(i){return gn(i).filter(t=>t.color).map(t=>({color:t.color,residues:t.residues.map(e=>({...e}))}))}function on(i,t){return JSON.stringify([i,t.map(e=>[H(e),e.start,e.end])])}function xn(i,t,e=1){let n=new Map;for(let s of gn(t)){if(!s.color)continue;let a=on(s.color,_(s.residues)),l=n.get(a);l?l.push(s):n.set(a,[s])}let o=new Set(t.map(s=>s.id)),r=[];for(let s of i){let a=O(s.color),l=_(s.residues);if(!a||l.length===0)continue;let c=n.get(on(a,l))?.shift(),d=c?.id??it(o,e);r.push({id:d,color:a,residues:c?c.residues.map(u=>({...u})):l,...W(c?.chains??[])})}return r}function De(i,t){return`${(i||"A").toUpperCase()}:${t}`}function rn(i){let t=new Map;for(let e of i){let n=O(e.color);if(n)for(let o of _(e.residues))for(let r=o.start;r<=o.end;r++)t.set(De(o.chain,r),n)}return t}function Ho(i,t){let e=[];for(let n of _(i)){let o=null;for(let r=n.start;r<=n.end+1;r++){let s=r<=n.end&&!t.has(De(n.chain,r));s&&o===null&&(o=r),!s&&o!==null&&(e.push(ln(n,o,r-1)),o=null)}}return e}function Sn(i,t,e){let n=rn(t),o=rn(e),r=new Set,s=new Map,a=i.map(c=>{if(!z(c))return c;let d;for(let u of _(c.residues))for(let p=u.start;p<=u.end;p++){let h=De(u.chain,p),g=o.get(h);g===void 0||g===n.get(h)||(r.add(h),d=g)}return!d||d===c.color?c:(s.set(c.id,d),{...c,color:d})});if(r.size===0)return{selections:a,highlights:[...e],recolored:s};let l=[];for(let c of e){let d=Ho(c.residues,r);d.length>0&&l.push({...c,residues:d})}return{selections:a,highlights:l,recolored:s}}function sn(i){let t=new Set;for(let e of _(i))for(let n=e.start;n<=e.end;n++)t.add(De(e.chain,n));return t}function kn(i,t,e,n=1,o=[]){let r=O(e),s=_(t),a=j(o);if(!r||s.length===0&&a.length===0)return{selections:[...i]};let l=Ne(i,n);return{selections:[...i,{id:l,color:r,residues:s,...W(a)}],id:l}}function an(i,t){let e=n=>JSON.stringify(_(n).map(o=>[(o.chain||"A").toUpperCase(),o.start,o.end]));return e(i)===e(t)}function Rn(i,t,e,n,o=1,r){let s=_(t),a=O(n),l=j(r),c=JSON.stringify(_e({residues:s,chains:l})),d=(f,S)=>f.filter(R=>!S.includes(H(R))),u=f=>{if(!z(f))return!1;if(an(f.residues,s)&&JSON.stringify(_e(f))===c)return!0;let S=j(f.chains);return l.length>0&&JSON.stringify(S)===JSON.stringify(l)&&an(d(f.residues,S),d(s,l))},p;for(let f=i.length-1;f>=0;f--)if(u(i[f])){p=i[f];break}let h=j(r??p?.chains),g={id:p?.id??Ne(i,o),label:e,color:a??p?.color??rt(i,s),residues:_([...s,...(p?.residues??[]).filter(f=>h.includes(H(f)))]),...W(h)};return{selections:p?i.map(f=>f.id===p.id?g:f):[...i,g],entry:g,...p?{previous:p}:{}}}function Cn(i,t,e,n,o){let r=i.find(l=>l.id===t&&z(l)),s=_(e);if(!r||s.length===0)return null;let a={id:t,label:n,color:O(o)??r.color??rt(i,s),residues:s,...W(To(r.chains,r.residues,s))};return i.map(l=>l.id===t?a:l)}function Oo(i,t=1){let e=fe(i);if(e.length===0)return"";let n=e.slice(0,Math.max(1,t)).map(r=>Ae(r)),o=e.length-n.length;return o>0?`${n.join(", ")} +${o} more`:n.join(", ")}function ut(i){let t=i.residues[0],e=t.chain||"A";return{id:i.id,note:i.label??"",region:Oo(i),chain_id:e,residue_number:t.start,end_residue_number:t.end,ranges:i.residues.map(n=>({...n})),...W(i.chains??[]),...i.color?{color:i.color}:{}}}function qe(i){return st(i).filter(t=>t.residues.length>0).map(ut)}function En(i,t){let e=i,n=e.note;if(typeof n!="string"||!n.trim())return null;let o=se(i);if(o.length===0)return null;let r=O(e.color);return{id:t,label:n.trim(),...r?{color:r}:{},residues:o,...W(j(e.chains))}}function Do(i,t){let e=[];for(let n of i)for(let o of t){if(H(n)!==H(o))continue;let r=Math.max(n.start,o.start),s=Math.min(n.end,o.end);r<=s&&e.push(ln(n,r,s))}return e}function pt(i,t){let e=[];for(let n of i){let o=z(n);if(o&&!t.labelled)continue;let r=!o&&t.touching?Do(n.residues,t.touching):n.residues.map(s=>({...s}));r.length!==0&&e.push({id:n.id,color:Le(n),residues:r,labelled:o})}return e}function Pn(i,t){let e=O(i);if(!e)return i;let n=1-Math.min(1,Math.max(0,t)),o=r=>Math.round(parseInt(e.slice(r,r+2),16)*n).toString(16).padStart(2,"0");return`#${o(1)}${o(3)}${o(5)}`}var ht=/^([A-Za-z0-9_]+)\s*\|/;function ye(i){return O(i.color)??ne}function qo(i,t,e){let n=Te(i);if(!n)return null;let o=i.region?i.region.match(ht)?.[1]:null,r=i.chain_id||i.chain||o;return{auth_asym_id:r?String(r).toUpperCase():"A",start_auth_residue_number:n.start,end_auth_residue_number:n.end,color:t,focus:e}}function gt(i,t,e){if(Array.isArray(i.ranges)&&i.ranges.length>0)return se(i).map(o=>({auth_asym_id:o.chain||"A",start_auth_residue_number:o.start,end_auth_residue_number:o.end,color:t,focus:e}));let n=qo(i,t,e);return n?[n]:[]}function ft(i,t,e,n){let o=i?.residues,r=i?.atoms,s=n(o?.auth_comp_id,t)||n(r?.auth_comp_id,e)||n(o?.label_comp_id,t)||n(r?.label_comp_id,e)||n(o?.comp_id,t)||"";return String(s).trim().toUpperCase()}function Vo(i){if(!i)return null;if(i.indices===void 0||i.indices===null)return typeof i.index=="number"?i.index:null;if(typeof i.indices=="number"){if(Number.isInteger(i.indices))return i.indices;{let t=new ArrayBuffer(8),e=new Float64Array(t),n=new Uint32Array(t);return e[0]=i.indices,n[0]}}if(typeof i.indices=="object"){if(typeof i.indices.start=="number")return i.indices.start;if(typeof i.indices.min=="number")return i.indices.min;if(typeof i.indices.get=="function")return i.indices.get(0);if(Array.isArray(i.indices)&&i.indices.length>0)return i.indices[0];if(i.indices.elements&&typeof i.indices.elements.get=="function")return i.indices.elements.get(0)}return null}function Tn(i){if(!i)return null;let t=null;if(i.elements&&i.elements.length>0)t=i.elements[0];else if(i.a&&i.a.unit)t=i.a;else if(i.bonds&&i.bonds.length>0){let e=i.bonds[0];e.a&&e.a.unit?t=e.a:e.u1&&e.u2&&(t={unit:e.u1,indices:e.index1})}if(!t)return null;try{let e=t.unit;if(!e)return null;let n=Vo(t);if(n!==null&&e.model&&e.model.atomicHierarchy){let o=e.model.atomicHierarchy,r=n;e.elements&&(r=typeof e.elements[n]=="number"?e.elements[n]:typeof e.elements.get=="function"?e.elements.get(n):n);let s=r;o.residueAtomSegments&&typeof o.residueAtomSegments.index=="function"?s=o.residueAtomSegments.index(r):o.residueAtomSegments&&o.residueAtomSegments.index&&typeof o.residueAtomSegments.index[r]=="number"&&(s=o.residueAtomSegments.index[r]);let a=o.residues,l=o.chains,c=(h,g)=>h&&typeof h.value=="function"?h.value(g):h?h[g]:null,d=c(a?.auth_seq_id,s),u=ft(o,s,r,c),p="";if(o.chainAtomSegments)try{let h=-1,g=o.chainAtomSegments.index;if(typeof g=="function"?h=g(r):g&&typeof g[r]=="number"?h=g[r]:g&&typeof g.get=="function"&&(h=g.get(r)),h<0&&o.chainAtomSegments.offsets){let b=o.chainAtomSegments.offsets,f=typeof b.length=="number"?b.length:typeof b.count=="number"?b.count:0,S=0,R=f-2;for(;S<=R;){let C=S+R>>>1,M=typeof b.get=="function"?b.get(C+1):b[C+1],v=typeof b.get=="function"?b.get(C):b[C];if(r>=M)S=C+1;else if(r<v)R=C-1;else{S=C;break}}h=S}h>=0&&(p=c(l?.auth_asym_id,h)||"")}catch{}if(p||(p=e.auth_asym_id||e.chainGroupId||"A"),d!=null&&d!=="")return{auth_seq_id:Number(d),...u?{auth_comp_id:u}:{},auth_asym_id:p}}}catch(e){console.warn("[BiomolecularViewer] Loci parse error:",e)}return null}async function bt(i,t,e){if(!t||!i)return;let n=null,o=null,r=typeof t=="object"?t.region||"":t,s=r.match(ht)?.[1];if(typeof t=="object"&&(n=Number(t.residue_number||t.start_residue_number)||null,o=Number(t.end_residue_number||n)||null),!n&&r){let h=r.replace(ht,"").replace(/\(Atom.*?\)/gi,"").trim().match(/\d+/g);h&&h.length>0&&(n=Number(h[0]),o=h.length>1?Number(h[1]):n)}if(!n){e&&e("Could not parse residue number from note.");return}o=o??n;let a=typeof t=="object"&&Array.isArray(t.ranges)&&t.ranges.length>0,l=a?mn(se(t),Number.POSITIVE_INFINITY):`${n}${o!==n?"\u2013"+o:""}`,c=i.visual;if(!c||typeof c.focus!="function"&&typeof c.highlight!="function"){e&&e("PDBe-Mol* camera API not available.");return}let d=typeof t=="object"&&(t.chain_id||t.chain)||s,u=a&&typeof t=="object"?gt(t,ye(t),!0):[{auth_asym_id:d?String(d).toUpperCase():"A",start_auth_residue_number:n,end_auth_residue_number:o,color:typeof t=="object"?ye(t):{r:255,g:80,b:80},focus:!0}];if(u.length===0){e&&e("Could not resolve region for note.");return}e&&e(`Zooming to residues ${l}\u2026`,{busy:!0});try{typeof c.focus=="function"&&await c.focus(u),typeof c.highlight=="function"&&await c.highlight({data:u}),e&&e(`Zoomed to residues ${l}.`)}catch(p){let h=p instanceof Error?p.message:String(p);e&&e(`Error zooming: ${h}`),console.warn("[BiomolecularViewer] Zoom error:",p)}}function _n(i,t,e,n){if(!i||!t||i.length<3||t.length<16)return null;let o=i[0],r=i[1],s=i[2],a=t[3]*o+t[7]*r+t[11]*s+t[15];if(a<=.01)return{sx:0,sy:0,visible:!1};let l=(t[0]*o+t[4]*r+t[8]*s+t[12])/a,c=(t[1]*o+t[5]*r+t[9]*s+t[13])/a,d=(t[2]*o+t[6]*r+t[10]*s+t[14])/a;if(d<-3||d>3)return{sx:0,sy:0,visible:!1};let u=(l*.5+.5)*e,p=(1-(c*.5+.5))*n,h=u>=-100&&u<=e+100&&p>=-100&&p<=n+100;return{sx:u,sy:p,visible:h}}function yt(i,t,e,n){if(!i||i.length===0)return null;for(let o=i.length-1;o>=0;o--){let r=Fo(i[o],t,e,n);if(r)return r}return null}function vt(i,t){return`${(i||"A").toUpperCase()}:${t}`}function An(i){let t=new Map,e=(o,r)=>o&&typeof o.value=="function"?o.value(r):o?o[r]:null,n=new Set;try{for(let o of i||[])for(let r of o?.units||[]){let s=r.model;if(!s||n.has(s))continue;n.add(s);let a=s.atomicHierarchy,l=a?.residues;if(!l)continue;let c=Number(l._rowCount??l.auth_seq_id?.rowCount??0),d=a.residueAtomSegments?.offsets,u=a.chainAtomSegments?.index;for(let p=0;p<c;p++){let h=d?Number(typeof d.get=="function"?d.get(p):d[p]):p,g=ft(a,p,h,e);if(!g)continue;let b=u==null?0:typeof u=="function"?u(h):typeof u.get=="function"?u.get(h):u[h]??0,f=String(e(a.chains?.auth_asym_id,b)||""),S=Number(e(l.auth_seq_id,p));f&&Number.isFinite(S)&&t.set(vt(f,S),g)}}}catch(o){console.warn("[BiomolecularViewer] Error reading residue names:",o)}return t}function Fo(i,t,e,n){try{if(!i.units)return null;let o=(r,s)=>r&&typeof r.value=="function"?r.value(s):r?r[s]:null;for(let r of i.units){let s=Uo(r,t,e,n,o);if(s)return s}}catch(o){console.warn("[BiomolecularViewer] Error in getResiduePositionFromUnits:",o)}return null}function Uo(i,t,e,n,o){let r=i.model;if(!r)return null;let s=i.elements,a=i.conformation;if(!s||!a||s.length===0)return null;let l=r.atomicHierarchy;if(!l)return null;let c=l.residueAtomSegments,d=l.chainAtomSegments,u=l.residues,p=l.chains,h=l.atoms,g=v=>c?typeof c.index=="function"?c.index(v):c.index&&typeof c.index[v]=="number"?c.index[v]:c.index&&typeof c.index.get=="function"?c.index.get(v):v:v,b=(v,k)=>{if(l.residues&&l.residues.chainIndex&&typeof l.residues.chainIndex[k]=="number")return l.residues.chainIndex[k];if(d){if(typeof d.index=="function")return d.index(v);if(d.index&&typeof d.index[v]=="number")return d.index[v];if(d.index&&typeof d.index.get=="function")return d.index.get(v)}return 0},f=v=>{let k=r.atomicConformation,P=0,y=0,w=0;if(k){let x=k.x,D=k.y,Y=k.z;x&&D&&Y&&(P=typeof x=="function"?x(v):x[v]??0,y=typeof D=="function"?D(v):D[v]??0,w=typeof Y=="function"?Y(v):Y[v]??0)}let E=a?.operator?.matrix;if(E&&E.length===16){let x=E[0]*P+E[4]*y+E[8]*w+E[12],D=E[1]*P+E[5]*y+E[9]*w+E[13],Y=E[2]*P+E[6]*y+E[10]*w+E[14];return[x,D,Y]}return[P,y,w]},S=0,R=0,C=0,M=0;for(let v=0;v<s.length;v++){let k=s[v],P=g(k);if(P==null)continue;if(t!=null){let E=o(u?.auth_seq_id,P);if(!(E!=null&&(Number(E)===Number(t)||String(E)===String(t))))continue}if(e&&String(o(p?.auth_asym_id,b(k,P))||i.auth_asym_id||"").toUpperCase()!==e.toUpperCase())continue;if(n){let E=ft(l,P,k,o);if(E&&E!==n.trim().toUpperCase())continue}let y=String(o(h?.label_atom_id,k)||o(h?.auth_atom_id,k)||"").trim().toUpperCase(),w=f(k);if(y==="CA")return w;S+=w[0],R+=w[1],C+=w[2],M++}return M>0?[S/M,R/M,C/M]:null}function Bo(i){if(typeof i=="number"){if(Number.isInteger(i))return[i];let n=new ArrayBuffer(8);new Float64Array(n)[0]=i;let[o,r]=new Int32Array(n),s=[];for(let a=o;a<r;a++)s.push(a);return s}let t=i;if(!t||typeof t.length!="number")return[];let e=[];for(let n=0;n<t.length;n++){let o=typeof t.get=="function"?t.get(n):t[n];typeof o=="number"&&e.push(o)}return e}function Mn(i,t){let e=i?.index;if(!e)return null;let n=typeof e=="function"?e(t):typeof e.get=="function"?e.get(t):e[t];return typeof n=="number"?n:null}function mt(i,{polymerOnly:t=!1}={}){let e=[],n=(o,r)=>o&&typeof o.value=="function"?o.value(r):o?o[r]:null;try{for(let o of i?.elements||[]){let r=o?.unit,s=r?.model?.atomicHierarchy;if(!s)continue;let a=new Set;for(let l of Bo(o.indices)){let c=r.elements,d=c?Number(typeof c.get=="function"?c.get(l):c[l]):l;if(!Number.isFinite(d))continue;let u=Mn(s.residueAtomSegments,d);if(u===null||a.has(u))continue;a.add(u);let p=Number(n(s.residues?.auth_seq_id,u));if(!Number.isFinite(p))continue;let h=Mn(s.chainAtomSegments,d)??0;if(t&&!zo(r.model,h))continue;let g=String(n(s.chains?.auth_asym_id,h)??"");e.push({chain:g||void 0,start:p,end:p})}}}catch(o){console.warn("[BiomolecularViewer] Error reading loci residues:",o)}return _(e)}function zo(i,t){let e=i?.atomicHierarchy?.index?.getEntityFromChain?.(t),n=typeof e=="number"?i?.entities?.data?.type?.value?.(e):void 0;return typeof n!="string"||n==="polymer"}function Ln(i,t){let e=o=>o.filter(r=>H(r)===t),n=e(mt(i,{polymerOnly:!0}));return n.length>0?n:e(mt(i))}function Nn(i){let t=i?.managers?.structure?.selection?.entries;if(!t||typeof t.values!="function")return[];let e=[];for(let n of t.values())e.push(...mt(n?.selection));return _(e)}var $n=[];var In="viewer-selection";import{css as Go,html as ae,LitElement as Yo,nothing as Jo}from"lit";import{customElement as Xo,property as Dn,query as Zo,state as qn}from"lit/decorators";import{repeat as Qo}from"lit/directives/repeat.js";import{customElement as jo,property as V}from"lit/decorators";import{classMap as Wo}from"lit/directives/class-map.js";import{customElement as Ko,property as wt}from"lit/decorators";var Z=class extends q{constructor(){super(...arguments);this.name="";this.filled=!1}connectedCallback(){super.connectedCallback(),this.setAttribute("aria-hidden","true")}render(){return this.name}};Z.styles=U`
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
  `,m([wt({type:String})],Z.prototype,"name",2),m([wt({type:String,reflect:!0})],Z.prototype,"size",2),m([wt({type:Boolean,reflect:!0})],Z.prototype,"filled",2),Z=m([Ko("agys-icon")],Z);function Ve(i,t){for(let e of i.getAttributeNames())(e==="title"||e.startsWith("aria-"))&&console.warn(`<${i.localName}> ignores ${e}; ${t}`)}var $=class extends q{constructor(){super();this.variant="secondary";this.disabled=!1;this.leadingIcon="";this.trailingIcon="";this.label="";this.tooltip="";this.iconOnly=!1;this.controls=[];this.describedBy=[];this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Ve(this,"use label, tooltip, pressed, expanded, haspopup, controls or describedBy.")}updated(e){(e.has("iconOnly")||e.has("label"))&&this.iconOnly&&!this.label&&console.warn("<agys-button icon-only> needs a label.",this);let n=this.renderRoot.querySelector("button");n&&(e.has("controls")&&"ariaControlsElements"in n&&(n.ariaControlsElements=Hn(this.controls)),e.has("describedBy")&&"ariaDescribedByElements"in n&&(n.ariaDescribedByElements=Hn(this.describedBy)))}get buttonClasses(){return Wo({"has-leading-icon":!!this.leadingIcon,"has-trailing-icon":!!this.trailingIcon,"icon-only":this.iconOnly})}render(){return T`<button
      type="button"
      class=${this.buttonClasses}
      ?disabled=${this.disabled}
      aria-label=${this.label||I}
      title=${this.tooltip||I}
      aria-pressed=${On(this.pressed)}
      aria-expanded=${On(this.expanded)}
      aria-haspopup=${this.haspopup??I}
    >${this.renderIcon(this.leadingIcon)}${this.iconOnly?I:T`<slot></slot>${this.renderIcon(this.trailingIcon)}`}</button>`}renderIcon(e){return e?T`<agys-icon name=${e}></agys-icon>`:I}};$.shadowRootOptions={...q.shadowRootOptions,delegatesFocus:!0},$.styles=U`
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
  `,m([V({type:String,reflect:!0})],$.prototype,"variant",2),m([V({type:String,reflect:!0})],$.prototype,"size",2),m([V({type:Boolean,reflect:!0})],$.prototype,"disabled",2),m([V({type:String,attribute:"leading-icon"})],$.prototype,"leadingIcon",2),m([V({type:String,attribute:"trailing-icon"})],$.prototype,"trailingIcon",2),m([V({type:String})],$.prototype,"label",2),m([V({type:String})],$.prototype,"tooltip",2),m([V({type:Boolean,reflect:!0,attribute:"icon-only"})],$.prototype,"iconOnly",2),m([V({type:Boolean,reflect:!0})],$.prototype,"pressed",2),m([V({type:Boolean})],$.prototype,"expanded",2),m([V({type:String})],$.prototype,"haspopup",2),m([V({attribute:!1})],$.prototype,"controls",2),m([V({attribute:!1})],$.prototype,"describedBy",2),$=m([jo("agys-button")],$);function Hn(i){return i.length?[...i]:null}function On(i){return i===void 0?I:i?"true":"false"}var ei="No selections yet",ti="No annotation";function Vn(i){i.stopPropagation()}var G=class extends Yo{constructor(){super(...arguments);this.notes=[];this.annotationsVisible=!1;this.editing=null;this.editDraft="";this.refocusEdit=!1}willUpdate(e){if(this.editing!==null){if(e.has("notes")&&!this.notes.some(n=>n.id===this.editing)){this.editing=null;return}this.refocusEdit=this.editInput!==void 0&&this.shadowRoot?.activeElement===this.editInput}}updated(){let e=this.editInput;this.refocusEdit&&e&&this.shadowRoot?.activeElement!==e&&(e.focus(),e.setSelectionRange(e.value.length,e.value.length)),this.refocusEdit=!1}emit(e,n){this.dispatchEvent(new CustomEvent(e,{detail:n,bubbles:!0,composed:!0}))}async startEdit(e){this.editing=e.id,this.editDraft=e.text,await this.updateComplete,this.editInput?.focus(),this.editInput?.select()}commitEdit(){let e=this.editing;if(e===null)return;this.editing=null;let n=this.notes.findIndex(r=>r.id===e),o=this.editDraft.trim();n>=0&&o&&o!==this.notes[n].text&&this.emit("annotation-rename",{index:n,text:o})}cancelEdit(){this.editing=null}render(){let e=this.notes.length,n=this.notes.map((o,r)=>({note:o,index:r})).reverse();return ae`
      <div class="bm-overlay-notes-items ${this.annotationsVisible?"":"dimmed"}">
        ${Qo(n,({note:o})=>o.id,({note:o,index:r})=>this.renderNote(o,r))}
      </div>
      <div id="bm-notes-empty" class="bm-hint" ?hidden=${e>0}>
        ${ei}</div>
    `}renderNote(e,n){let o={index:n,residue:null},r=this.editing===e.id,s=e.text!=="",a=s?"Edit this annotation":"Add an annotation";return ae`
      <div class="bm-overlay-note-item ${r?"editing":""}"
           style="--bm-note-color: ${e.color}"
           title=${r?"":"Click to zoom to these residues"}
           @click=${()=>{r||this.emit("annotation-zoom",o)}}
           @mouseenter=${()=>{this.emit("annotation-hover",o)}}
           @mouseleave=${()=>{this.emit("annotation-hover-end",null)}}>
        <div class="bm-note-header">
          ${r?this.renderEditField():ae`
            <agys-button class="bm-btn-edit-note" variant="ghost" icon-only
                    leading-icon="edit" label=${a} tooltip=${a}
                    @click=${l=>{l.stopPropagation(),this.startEdit(e)}}></agys-button>
            <div class="bm-note-text ${s?"":"empty"}">${s?e.text:ti}</div>`}
          <div class="bm-note-actions">
            ${r?this.renderEditActions():Jo}
            <agys-button class="bm-btn-del" variant="danger" icon-only
                    leading-icon="delete" label="Delete this selection"
                    tooltip="Delete this selection"
                    @click=${l=>{l.preventDefault(),l.stopPropagation(),this.emit("annotation-delete",{index:n})}}></agys-button>
          </div>
        </div>
        <div class="bm-note-residues">
          ${e.residues.map((l,c)=>ae`
            <button class="bm-note-residue" title="Zoom to ${l}"
                    @click=${d=>{d.stopPropagation(),this.emit("annotation-zoom",{index:n,residue:c})}}
                    @mouseenter=${()=>{this.emit("annotation-hover",{index:n,residue:c})}}
                    @mouseleave=${()=>{this.emit("annotation-hover",o)}}>${l}</button>`)}
        </div>
      </div>
    `}renderEditField(){let e=n=>{n.stopPropagation(),n.key==="Enter"?(n.preventDefault(),this.commitEdit()):n.key==="Escape"&&(n.preventDefault(),this.cancelEdit())};return ae`
      <input class="bm-note-edit-input" type="text" spellcheck="true"
             aria-label="Annotation text" .value=${this.editDraft}
             @input=${n=>{this.editDraft=n.target.value}}
             @keydown=${e} @keyup=${Vn} @keypress=${Vn}>
    `}renderEditActions(){return ae`
      <agys-button class="bm-btn-save-note" variant="primary" icon-only
              leading-icon="check" label="Save the annotation"
              tooltip="Save (Enter)"
              @click=${e=>{e.stopPropagation(),this.commitEdit()}}></agys-button>
      <agys-button class="bm-btn-cancel-note" variant="ghost" icon-only
              leading-icon="close" label="Cancel editing"
              tooltip="Cancel (Escape)"
              @click=${e=>{e.stopPropagation(),this.cancelEdit()}}></agys-button>
    `}};G.styles=Go`
    :host {
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    /*
     * Two independent selectors: the host when it carries [hidden], and any
     * shadow element that carries [hidden]. Each hides only itself. Needed
     * because our display rules would otherwise override the UA [hidden] rule.
     */
    :host([hidden]),
    [hidden] {
      display: none !important;
    }
    button,
    input {
      font: inherit;
      color: inherit;
      margin: 0;
    }
    button:focus-visible,
    input:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .bm-hint {
      font-size: 11px;
      line-height: 1.4;
      color: var(--agys-ink-soft);
    }

    /* Hidden annotations: the list stays, dimmed. */
    .bm-overlay-notes-items.dimmed {
      opacity: 0.55;
    }
    /*
     * The note color shows as an inset bar and a light tint; text stays on
     * --agys-ink so it keeps AA contrast whatever color is picked.
     */
    .bm-overlay-note-item {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 6px;
      margin-bottom: 3px;
      padding: 7px 9px;
      background: color-mix(
          in srgb, var(--bm-note-color, var(--bm-annot)) 12%, transparent);
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-md);
      cursor: pointer;
      transition: background-color 0.15s ease;
    }
    /* The note color strip, 3px. The pseudo-element covers the whole card
       (radius inherited) and a mask keeps only the left strip, so the strip
       is clipped by the card's 8px corners rather than overhanging them,
       with a straight inner edge. Same technique as the Citations cards. */
    .bm-overlay-note-item::before {
      content: '';
      position: absolute;
      inset: 0;
      border-radius: inherit;
      background-color: var(--bm-note-color, var(--bm-annot));
      -webkit-mask: linear-gradient(to right, #000 0 3px, transparent 3px);
      mask: linear-gradient(to right, #000 0 3px, transparent 3px);
      pointer-events: none;
    }
    .bm-overlay-note-item:hover,
    .bm-overlay-note-item.editing {
      background: color-mix(
          in srgb, var(--bm-note-color, var(--bm-annot)) 20%, transparent);
    }
    .bm-overlay-note-item.editing {
      cursor: default;
    }
    .bm-note-header {
      display: flex;
      align-items: center;
      gap: 4px;
      min-width: 0;
    }
    .bm-note-actions {
      display: flex;
      flex-shrink: 0;
      align-items: center;
      gap: 4px;
      margin-left: auto;
    }
    .bm-note-text {
      flex: 1 1 auto;
      min-width: 0;
      font-weight: 600;
      overflow-wrap: anywhere;
    }
    .bm-note-text.empty {
      font-weight: normal;
      font-style: italic;
      color: var(--agys-ink-soft);
    }
    .bm-note-edit-input {
      flex: 1 1 auto;
      min-width: 0;
      height: 24px;
      box-sizing: border-box;
      padding: 0 8px;
      font-weight: 600;
      color: var(--agys-ink);
      background: var(--agys-paper);
      border: 1px solid transparent;
      border-radius: var(--agys-radius-sm);
      cursor: text;
    }
    .bm-note-edit-input:focus {
      border-color: var(--bm-accent-line);
    }
    .bm-note-residues {
      display: flex;
      flex-wrap: wrap;
      gap: 4px;
    }
    .bm-note-residue {
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      box-sizing: border-box;
      padding: 0 8px;
      font-family: var(--agys-font-mono);
      font-size: 11px;
      line-height: 1;
      white-space: nowrap;
      border: none;
      border-radius: 999px;
      background: var(--agys-sunken);
      color: var(--agys-ink);
      cursor: pointer;
      transition: background-color 0.15s ease;
    }
    .bm-note-residue:hover {
      background: var(--agys-hover);
    }
    .bm-note-residue:active {
      background: var(--agys-pressed);
    }
    /* The pencil keeps the note's colour, at rest and on hover. The copies
       on the card avoid a token that refers to itself. */
    .bm-overlay-note-item {
      --bm-edit-ink-soft: var(--bm-note-color, var(--agys-ink-soft));
      --bm-edit-ink: var(--bm-note-color, var(--agys-ink));
    }
    .bm-btn-edit-note {
      --agys-ink-soft: var(--bm-edit-ink-soft);
      --agys-ink: var(--bm-edit-ink);
    }
  `,m([Dn({attribute:!1})],G.prototype,"notes",2),m([Dn({type:Boolean})],G.prototype,"annotationsVisible",2),m([qn()],G.prototype,"editing",2),m([qn()],G.prototype,"editDraft",2),m([Zo(".bm-note-edit-input")],G.prototype,"editInput",2),G=m([Xo("bm-annotations-list")],G);import{css as ni,html as ve,LitElement as oi,nothing as Fn}from"lit";import{customElement as ii,state as St}from"lit/decorators";var xt={red:"#ff1f3d",orange:"#ffc266",yellow:"#f2ff00",green:"#2ee693",cyan:"#00f0ff",blue:"#00a2ff",magenta:"#a200ff"};var we=[{name:"magenta",hex:xt.magenta},...Object.entries(xt).filter(([i])=>i!=="magenta").map(([i,t])=>({name:i,hex:t})),{name:"pink",hex:ne}];function Un(i){i.stopPropagation()}var Q=class extends oi{constructor(){super(...arguments);this.color=we[0].hex;this.customOpen=!1;this.hexDraft=""}render(){return ve`
      ${this.renderSwatches()}
      ${this.customOpen?this.renderCustomRow():Fn}
    `}renderSwatches(){let e=this.color.toLowerCase(),o=!we.some(r=>r.hex.toLowerCase()===e);return ve`
      <div class="bm-swatches" role="group" aria-label="Color">
        ${we.map(r=>{let s=r.hex.toLowerCase()===e;return ve`
          <button class="bm-swatch ${s?"marked":""}"
                  style="--bm-swatch: ${r.hex}"
                  data-color=${r.hex}
                  title=${r.name} aria-label="Color ${r.name}"
                  aria-pressed=${s?"true":"false"}
                  @click=${()=>{this.color=r.hex.toLowerCase(),this.customOpen=!1}}></button>`})}
        <label class="bm-swatch bm-swatch-custom ${o?"marked":""}"
               style=${o?`--bm-swatch: ${e}`:""}
               title="Custom color"><agys-icon
                 name="colorize"></agys-icon><input
            class="bm-custom-picker" type="color"
            aria-label="Custom color" .value=${e}
            @click=${()=>{this.customOpen=!0,this.hexDraft||(this.hexDraft=e)}}
            @input=${r=>{let s=r.target.value.toLowerCase();this.hexDraft=s,this.color=s}}></label>
      </div>
    `}renderCustomRow(){let e=this.hexDraft.trim(),n=O(e.startsWith("#")?e:`#${e}`),o=e!==""&&!n,r=s=>{s.stopPropagation(),s.key==="Enter"&&s.preventDefault()};return ve`
      <div class="bm-custom-row">
        <input class="bm-hex ${o?"invalid":""}" type="text"
               placeholder="#rrggbb" maxlength="7" spellcheck="false"
               autocomplete="off" title="Hex color, #rrggbb"
               aria-label="Custom color hex, #rrggbb"
               aria-invalid=${o?"true":"false"}
               .value=${this.hexDraft}
               @input=${s=>{this.hexDraft=s.target.value;let a=this.hexDraft.trim(),l=O(a.startsWith("#")?a:`#${a}`);l&&(this.color=l)}}
               @keydown=${r} @keyup=${Un}
               @keypress=${Un}>
      </div>
      ${o?ve`<div class="bm-hex-error" role="alert">
        Enter a color as #rrggbb</div>`:Fn}
    `}};Q.styles=ni`
    :host {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    :host([hidden]),
    [hidden] {
      display: none !important;
    }
    button,
    input {
      font: inherit;
      color: inherit;
      margin: 0;
    }
    button:focus-visible,
    input:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }

    /* Round swatches and the custom color button. 24px circles meet the
       WCAG 2.5.8 target size; selection is an outline ring (a shape
       change), so it never relies on hue. */
    .bm-swatches {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
    }
    .bm-swatch {
      position: relative;
      flex: 0 0 auto;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      box-sizing: border-box;
      padding: 0;
      border: none;
      border-radius: 50%;
      background: var(--bm-swatch, transparent);
      /* Neon swatches (yellow, green, cyan) are near-invisible on a light
         canvas (~1.1:1). The edge is the swatch's own hue pulled toward the
         ink color, which follows the host theme, so every swatch keeps a
         >= 3:1 boundary (WCAG 1.4.11) on light, dark and custom themes. */
      box-shadow: inset 0 0 0 1.5px
          color-mix(in oklab, var(--bm-swatch, transparent) 55%,
                    var(--agys-ink));
      cursor: pointer;
      transition: transform 0.1s ease;
    }
    .bm-swatch:hover {
      transform: scale(1.1);
    }
    .bm-swatch.marked {
      outline: 2px solid var(--agys-ink);
      outline-offset: 2px;
    }
    .bm-swatch-custom {
      position: relative;
      overflow: hidden;
      color: var(--agys-ink-soft);
      background: var(--bm-swatch, transparent);
    }
    .bm-swatch-custom:focus-within {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .bm-swatch-custom agys-icon {
      pointer-events: none;
    }
    .bm-swatch-custom.marked agys-icon {
      color: #ffffff;
      mix-blend-mode: difference;
    }
    /* The native color input covers the eyedropper, invisible, so clicks
       reach it and the browser opens its picker next to the eyedropper. */
    .bm-custom-picker {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      padding: 0;
      border: none;
      opacity: 0;
      cursor: pointer;
    }

    .bm-custom-row {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    .bm-hex {
      flex: 1 1 auto;
      min-width: 0;
      height: var(--agys-control-h);
      box-sizing: border-box;
      padding: 0 8px;
      font-family: var(--agys-font-mono);
      font-size: 12px;
      color: var(--agys-ink);
      background: var(--agys-sunken);
      border: 1px solid transparent;
      border-radius: var(--agys-radius-sm);
      transition: background-color 0.15s ease, border-color 0.15s ease;
    }
    .bm-hex::placeholder {
      color: var(--agys-ink-faint);
      opacity: 1;
    }
    .bm-hex:focus {
      background: var(--agys-paper);
      border-color: var(--bm-accent-line);
    }
    .bm-hex.invalid {
      border-color: var(--agys-bad);
    }
    .bm-hex-error {
      color: var(--agys-bad);
      font-size: 11px;
    }
  `,m([St()],Q.prototype,"color",2),m([St()],Q.prototype,"customOpen",2),m([St()],Q.prototype,"hexDraft",2),Q=m([ii("bm-color-picker")],Q);import{css as ri,html as si,LitElement as ai}from"lit";import{customElement as li,property as ci,query as di,state as ui}from"lit/decorators";function Bn(i){i.stopPropagation()}var ee=class extends ai{constructor(){super(...arguments);this.hasSelection=!1;this.draft=""}emit(e,n){this.dispatchEvent(new CustomEvent(e,{detail:n,bubbles:!0,composed:!0}))}save(){if(!this.hasSelection)return;let e=this.picker?.color??we[0].hex;this.emit("selection-save",{hex:e,text:this.draft.trim()}),this.draft=""}render(){let e=n=>{n.stopPropagation(),n.key==="Enter"&&!n.shiftKey&&(n.preventDefault(),this.save())};return si`
      <div class="bm-field">
        <div id="bm-color-label" class="bm-field-label">Color</div>
        <bm-color-picker role="group" aria-labelledby="bm-color-label">
        </bm-color-picker>
      </div>
      <div class="bm-field">
        <label class="bm-field-label" for="bm-note-input">Annotation
          <span class="bm-optional">(optional)</span></label>
        <textarea id="bm-note-input" class="bm-note-input" rows="2"
                  placeholder="Enter annotation" spellcheck="true"
                  .value=${this.draft}
                  @input=${n=>{this.draft=n.target.value}}
                  @keydown=${e} @keyup=${Bn}
                  @keypress=${Bn}></textarea>
        <div class="bm-save-row">
          <agys-button id="bm-selection-save" variant="primary"
                  ?disabled=${!this.hasSelection}
                  @click=${()=>{this.save()}}>Save</agys-button>
        </div>
      </div>
    `}};ee.styles=ri`
    :host {
      display: flex;
      flex-direction: column;
      gap: 16px;
    }
    :host([hidden]),
    [hidden] {
      display: none !important;
    }
    button,
    textarea {
      font: inherit;
      color: inherit;
      margin: 0;
    }
    button:focus-visible,
    textarea:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .bm-field {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .bm-field-label {
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.02em;
      color: var(--agys-ink-soft);
    }
    .bm-optional {
      font-weight: normal;
    }
    .bm-note-input {
      box-sizing: border-box;
      width: 100%;
      min-height: 56px;
      max-height: 160px;
      padding: 6px 8px;
      resize: vertical;
      font-family: var(--agys-font);
      font-size: 12px;
      line-height: 1.4;
      color: var(--agys-ink);
      background: var(--agys-sunken);
      border: 1px solid transparent;
      border-radius: var(--agys-radius-sm);
      transition: background-color 0.15s ease, border-color 0.15s ease;
    }
    .bm-note-input::placeholder {
      color: var(--agys-ink-soft);
      opacity: 1;
    }
    .bm-note-input:focus {
      background: var(--agys-paper);
      border-color: var(--bm-accent-line);
    }
    .bm-save-row {
      display: flex;
      justify-content: flex-end;
      gap: 6px;
    }
  `,m([ci({type:Boolean})],ee.prototype,"hasSelection",2),m([ui()],ee.prototype,"draft",2),m([di("bm-color-picker")],ee.prototype,"picker",2),ee=m([li("bm-selection-editor")],ee);import{css as gi,html as le,LitElement as fi,nothing as bi}from"lit";import{customElement as yi,property as zn}from"lit/decorators";import{customElement as pi,property as Fe}from"lit/decorators";import{classMap as hi}from"lit/directives/class-map.js";var B=class extends q{constructor(){super();this.value="";this.selected=!1;this.disabled=!1;this.tooltip="";this.addEventListener("click",e=>{this.disabled&&e.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Ve(this,"use tooltip, and put the label in its content.")}get control(){let e=this.parentElement;return e?.localName==="agys-segments"?e:null}willUpdate(){let e=this.control;e&&(this.selected=this.value===e.value)}get segmentClasses(){return hi({segment:!0,selected:this.selected,disabled:this.disabled})}render(){return T`<button
      type="button"
      class=${this.segmentClasses}
      ?disabled=${this.disabled}
      aria-pressed=${this.selected?"true":"false"}
      title=${this.tooltip||I}
    ><slot></slot></button>`}};B.shadowRootOptions={...q.shadowRootOptions,delegatesFocus:!0},B.styles=U`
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
  `,m([Fe({reflect:!0})],B.prototype,"value",2),m([Fe({type:Boolean,reflect:!0})],B.prototype,"selected",2),m([Fe({type:Boolean,reflect:!0})],B.prototype,"disabled",2),m([Fe({type:String})],B.prototype,"tooltip",2),B=m([pi("agys-segment")],B);import{customElement as mi,property as kt}from"lit/decorators";var te=class extends q{constructor(){super();this.currentValue="";this.wrap=!1;this.dense=!1;this.refreshSegments=()=>{for(let e of this.segments)e.requestUpdate()};this.addEventListener("click",e=>{let n=e.target,o=n instanceof Element?n.closest("agys-segment"):null;if(!o||o.parentElement!==this)return;let r=this.value;if(o.value===r)return;this.value=o.value;let s=new Event("change",{bubbles:!0,cancelable:!0});this.dispatchEvent(s)||(this.value=r)})}get value(){return this.currentValue}set value(e){this.currentValue=e,this.refreshSegments()}connectedCallback(){super.connectedCallback(),this.setAttribute("role","group")}get segments(){return Array.from(this.children).filter(e=>e instanceof B)}render(){return T`<slot @slotchange=${this.refreshSegments}></slot>`}};te.styles=U`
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
  `,m([kt({reflect:!0})],te.prototype,"value",1),m([kt({type:Boolean,reflect:!0})],te.prototype,"wrap",2),m([kt({type:Boolean,reflect:!0})],te.prototype,"dense",2),te=m([mi("agys-segments")],te);var vi=[{value:"residue",label:"Residue"},{value:"chain",label:"Chain"}],wi="Select residues, use SHIFT click to select a range, CTRL / CMD click to add or remove",xi="Shift+click selects a range; Ctrl / Cmd+click adds or removes; Escape clears.",oe=class extends fi{constructor(){super(...arguments);this.selection={ranges:[],items:[]};this.granularity="residue"}emit(e,n){this.dispatchEvent(new CustomEvent(e,{detail:n,bubbles:!0,composed:!0}))}render(){let e=this.selection.ranges.length===0;return le`
      <div class="bm-stack">
        <div class="bm-select-row">
          <span id="bm-select-label" class="bm-label">Select</span>
          <agys-segments aria-labelledby="bm-select-label"
                         .value=${this.granularity}
                         @change=${n=>{n.preventDefault(),this.emit("granularity-change",{granularity:n.target.value})}}>
            ${vi.map(n=>le`
              <agys-segment data-granularity=${n.value}
                      value=${n.value}
                      tooltip="Click to select a whole ${n.value}"
                      >${n.label}</agys-segment>`)}
          </agys-segments>
        </div>
        ${e?this.renderEmpty():this.renderList()}
        ${e?bi:le`<div id="bm-selection-hint" class="bm-hint">${xi}</div>`}
      </div>
    `}renderEmpty(){return le`<div id="bm-selection-empty" class="bm-selection-empty"
        role="status">${wi}</div>`}renderList(){let{items:e}=this.selection;return le`
      <div class="bm-list-header">
        <span id="bm-selection-count" class="bm-selection-count">${e.length} selected</span>
        <agys-button id="bm-selection-clear" variant="ghost"
                tooltip="Deselect everything"
                @click=${()=>{this.emit("selection-clear",null)}}>Clear</agys-button>
      </div>
      <ul id="bm-selection-list" class="bm-selection-list"
          aria-label="Selected residues">
        ${e.map(n=>this.renderItem(n))}
      </ul>
    `}renderItem(e){let n=`Remove ${e.label} from selection`;return le`
      <li class="bm-selection-item">
        <span class="bm-selection-label" title=${e.label}>${e.label}</span>
        <button class="bm-selection-remove" title=${n}
                aria-label=${n}
                @click=${()=>{this.emit("selection-remove",{item:e})}}><agys-icon name="close" size="sm"></agys-icon></button>
      </li>
    `}};oe.styles=gi`
    :host {
      display: block;
    }
    :host([hidden]),
    [hidden] {
      display: none !important;
    }
    .bm-stack {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    button {
      font: inherit;
      color: inherit;
      margin: 0;
    }
    button:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .bm-label,
    .bm-hint,
    .bm-selection-count,
    .bm-selection-empty {
      font-size: 11px;
      color: var(--agys-ink-soft);
    }
    .bm-label {
      font-weight: 600;
      letter-spacing: 0.02em;
    }
    .bm-selection-count {
      font-weight: 600;
      letter-spacing: 0.02em;
    }
    .bm-hint,
    .bm-selection-empty {
      line-height: 1.4;
    }
    .bm-selection-empty {
      overflow-wrap: anywhere;
    }

    /* Residue | Chain segmented control. */
    .bm-select-row {
      display: flex;
      align-items: center;
      gap: 8px;
    }

    /* "N selected", Clear and the list. */
    .bm-list-header {
      display: flex;
      align-items: center;
      gap: 6px;
    }
    #bm-selection-clear {
      margin-left: auto;
    }
    /* Wrapping chips, as in the notes list; about six rows, then the
       list scrolls. */
    .bm-selection-list {
      display: flex;
      flex-wrap: wrap;
      align-content: flex-start;
      gap: 4px;
      max-height: 136px;
      margin: 0;
      padding: 0;
      overflow-y: auto;
      list-style: none;
    }
    /* Kept in step with .bm-note-residue (bm-annotations-list.ts). */
    .bm-selection-item {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      max-width: 100%;
      min-height: 24px;
      box-sizing: border-box;
      padding: 0 2px 0 8px;
      border: none;
      border-radius: 999px;
      background: var(--agys-sunken);
      color: var(--agys-ink);
      transition: background-color 0.15s ease;
    }
    .bm-selection-item:hover,
    .bm-selection-item:focus-within {
      background: var(--agys-hover);
    }
    .bm-selection-label {
      min-width: 0;
      font-family: var(--agys-font-mono);
      font-size: 11px;
      line-height: 1.6;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .bm-selection-remove {
      display: inline-flex;
      flex: 0 0 auto;
      align-items: center;
      justify-content: center;
      width: 20px;
      height: 20px;
      padding: 0;
      background: transparent;
      border: none;
      border-radius: 999px;
      color: var(--agys-ink-soft);
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .bm-selection-remove:hover {
      color: var(--agys-ink);
      background: var(--agys-pressed);
    }
    .bm-selection-remove:focus-visible {
      outline-offset: 0;
    }
  `,m([zn({attribute:!1})],oe.prototype,"selection",2),m([zn()],oe.prototype,"granularity",2),oe=m([yi("bm-selection-list")],oe);import{css as Si,html as A,LitElement as ki,nothing as Rt}from"lit";import{customElement as Ri,property as F,state as Wn}from"lit/decorators";var Kn=["cartoon","stick","sphere","surface","line"],jn=[{rep:"cartoon",label:"Cartoon",title:"Cartoon (Helices & Sheets)"},{rep:"stick",label:"Stick",title:"Stick"},{rep:"sphere",label:"Sphere",title:"Sphere (van der Waals)"},{rep:"surface",label:"Surface",title:"Surface"},{rep:"line",label:"Line",title:"Line"}],ce=[{key:"waters",kind:"water",id:"bm-toggle-waters-btn",label:"Waters",title:"Toggle Waters / Solvent visibility",icon:"water_drop"},{key:"sugars",kind:"carbohydrate",id:"bm-toggle-sugars-btn",label:"Sugars",title:"Toggle Sugars / Carbohydrates visibility",icon:"cookie"},{key:"ligands",kind:"ligand",id:"bm-toggle-ligands-btn",label:"Ligands",title:"Toggle Ligands visibility",icon:"science"},{key:"sidechains",kind:"sidechain",id:"bm-toggle-sidechains-btn",label:"Sidechains",title:"Toggle Sidechain sticks visibility",icon:"hub"}];var Jn="bm-side-panel-collapsed",Xn="bm-side-panel-width",Et=300,Ue=220,Ct=640,Ci=200,Ei=16;function Zn(i,t=0){let e=Ct;return t>0&&(e=Math.min(e,t-Ci)),e=Math.max(e,Ue),Number.isFinite(i)?Math.round(Math.min(Math.max(i,Ue),e)):Et}function Pi(){try{let i=window.localStorage?.getItem(Xn);if(i)return Zn(Number(i))}catch{}return Et}function Mi(i){try{window.localStorage?.setItem(Xn,String(i))}catch{}}function Gn(){try{let i=window.localStorage?.getItem(Jn),t=i?JSON.parse(i):[];if(Array.isArray(t))return new Set(t.filter(e=>typeof e=="string"))}catch{}return new Set}function Ti(i){try{window.localStorage?.setItem(Jn,JSON.stringify([...i].sort()))}catch{}}var _i=[{key:"veryHighPct",id:"bm-plddt-pct-vhigh",label:"Very High",range:"(>90)",color:"var(--bm-plddt-vhigh)"},{key:"confidentPct",id:"bm-plddt-pct-conf",label:"Confident",range:"(70\u201390)",color:"var(--bm-plddt-conf)"},{key:"lowPct",id:"bm-plddt-pct-low",label:"Low",range:"(50\u201370)",color:"var(--bm-plddt-low)"},{key:"veryLowPct",id:"bm-plddt-pct-vlow",label:"Very Low",range:"(<50)",color:"var(--bm-plddt-vlow)"}];function Yn(i,t,e,n,o=!1){let r=`${t?"Hide":"Show"} ${e}`;return A`<agys-button id=${i} class="bm-eye-btn" variant="ghost" icon-only
      leading-icon=${t?"visibility":"visibility_off"}
      label=${r} tooltip=${r} .pressed=${t}
      ?hidden=${o} ?disabled=${o}
      @click=${s=>{s.stopPropagation(),n()}}></agys-button>`}var L=class extends ki{constructor(){super(...arguments);this.representation="cartoon";this.components={waters:!1,sugars:!1,ligands:!0,sidechains:!1};this.availableComponents=null;this.domains=[];this.plddtAvailable=!1;this.docked=!1;this.plddtMetrics=null;this.plddtColoring=!1;this.annotationsVisible=!1;this.notes=[];this.selection={ranges:[],items:[]};this.granularity="residue";this.width=Pi();this.collapsed=Gn();this.dragging=!1;this.drag=null;this.onResizerPointerDown=e=>{if(e.button===0){e.preventDefault(),e.stopPropagation(),this.drag={pointerId:e.pointerId,startX:e.clientX,startWidth:this.width};try{e.currentTarget.setPointerCapture(e.pointerId)}catch{}this.setDragging(!0)}};this.onResizerPointerMove=e=>{let n=this.drag;!n||e.pointerId!==n.pointerId||this.setWidth(n.startWidth+(n.startX-e.clientX),!1)};this.onResizerPointerEnd=e=>{!this.drag||e.pointerId!==this.drag.pointerId||(this.drag=null,this.setDragging(!1),this.setWidth(this.width,!0))};this.onResizerKeyDown=e=>{let n=Ei*(e.shiftKey?4:1),o=null;e.key==="ArrowLeft"&&(o=this.width+n),e.key==="ArrowRight"&&(o=this.width-n),e.key==="Home"&&(o=Ue),e.key==="End"&&(o=Ct),o!==null&&(e.preventDefault(),e.stopPropagation(),this.setWidth(o,!0))};this.onResizerDoubleClick=e=>{e.stopPropagation(),this.setWidth(Et,!0)}}connectedCallback(){super.connectedCallback(),this.applyWidth()}disconnectedCallback(){super.disconnectedCallback(),this.drag=null,this.dragging=!1}willUpdate(e){(e.has("width")||e.has("docked"))&&this.applyWidth()}emit(e,n){this.dispatchEvent(new CustomEvent(e,{detail:n,bubbles:!0,composed:!0}))}applyWidth(){this.docked||this.parentElement?.style.setProperty("--bm-side-panel-width",`${this.width}px`)}setWidth(e,n){let o=this.parentElement?.getBoundingClientRect().width??0;this.width=Zn(e,o),this.applyWidth(),n&&(Mi(this.width),this.emit("panel-resize",{width:this.width}))}isSectionExpanded(e){return!this.collapsed.has(e)}setSectionExpanded(e,n){let o=Gn();n?o.delete(e):o.add(e),Ti(o),this.collapsed=o}setDragging(e){this.dragging=e,this.parentElement?.classList.toggle("bm-resizing",e)}render(){return A`
      ${this.docked?Rt:A`<div id="bm-side-panel-resizer"
           class="bm-side-panel-resizer ${this.dragging?"dragging":""}"
           role="separator"
           aria-orientation="vertical"
           aria-controls="bm-side-panel-content"
           aria-label="Resize the controls panel"
           aria-valuenow=${String(this.width)}
           aria-valuemin=${String(Ue)}
           aria-valuemax=${String(Ct)}
           title="Drag to resize the panel; double-click to reset"
           tabindex="0"
           @pointerdown=${this.onResizerPointerDown}
           @pointermove=${this.onResizerPointerMove}
           @pointerup=${this.onResizerPointerEnd}
           @pointercancel=${this.onResizerPointerEnd}
           @dblclick=${this.onResizerDoubleClick}
           @keydown=${this.onResizerKeyDown}></div>`}
      <aside id="bm-side-panel-content" class="bm-side-panel"
             aria-label="Viewer controls">
        ${this.renderSection("bm-section-style",A`Representation`,this.renderRepresentation())}
        ${this.renderSection("bm-section-components",A`Components`,this.renderComponents())}
        ${this.renderConfidenceSection()}
        ${this.renderSection("bm-section-selection",A`Select &amp; customize`,A`
          <div class="bm-annotate-card">
            <bm-selection-list id="bm-selection-list"
                               .selection=${this.selection}
                               .granularity=${this.granularity}>
            </bm-selection-list>
            <bm-selection-editor id="bm-selection-editor"
                .hasSelection=${this.selection.ranges.length>0}>
            </bm-selection-editor>
          </div>`)}
        ${this.renderAnnotationsSection()}
      </aside>
    `}renderSection(e,n,o,r={}){let s=this.isSectionExpanded(e);return A`
      <section id=${e} class="bm-section ${s?"":"collapsed"} ${r.fill?"bm-section-fill":""}"
               ?hidden=${r.hidden??!1}>
        <div class="bm-section-header">
          <h2 class="bm-section-title">
            <button class="bm-section-toggle"
                    aria-expanded=${s?"true":"false"}
                    aria-controls="${e}-body"
                    @click=${a=>{a.stopPropagation(),this.setSectionExpanded(e,!s)}}>
              <agys-icon class="bm-section-chevron"
                         name="expand_more"></agys-icon>
              <span>${n}</span>
            </button>
          </h2>
          ${r.actions?A`<div class="bm-section-actions">${r.actions}</div>`:Rt}
        </div>
        <div id="${e}-body" class="bm-section-body">${o}</div>
      </section>
    `}renderRepresentation(){return A`
      <div class="bm-card">
        <agys-segments wrap dense aria-label="Representation"
                       .value=${this.representation}
                       @change=${e=>{e.preventDefault(),this.emit("rep-change",{rep:e.target.value})}}>
          ${jn.map(e=>A`
            <agys-segment id="bm-rep-${e.rep}"
                    value=${e.rep}
                    data-rep=${e.rep}
                    tooltip=${e.title}>${e.label}</agys-segment>`)}
        </agys-segments>
      </div>
      ${this.domains.length>0?this.renderDomains():Rt}
    `}renderDomains(){return A`
      <div id="bm-coloring-panel" class="bm-card">
        <div id="bm-domains-legend" class="bm-domains-legend">
          <div class="bm-domains-title">Rigid Domains (PAE):</div>
          ${this.domains.map((e,n)=>A`
            <div class="bm-domain-item">
              <span>Domain ${n+1}: residues ${e.start}–${e.end} (${e.length} AAs)</span>
            </div>`)}
        </div>
      </div>
    `}renderComponents(){let e=this.availableComponents;return A`
      <div class="bm-card">
        <div class="bm-chip-btn-group">
          ${ce.map(n=>{let o=this.components[n.key],r=e!==null&&!e[n.kind];return A`
            <button id=${n.id}
                    class="bm-chip-btn ${o&&!r?"active":""} ${r?"unavailable":""}"
                    data-component=${n.key}
                    title=${n.title}
                    aria-pressed=${o&&!r?"true":"false"}
                    @click=${s=>{s.preventDefault(),this.emit("component-toggle",{key:n.key})}}><agys-icon class="bm-chip-icon" name=${n.icon}
                    size="sm"></agys-icon>${n.label}</button>`})}
        </div>
      </div>
    `}renderConfidenceSection(){let e=this.plddtAvailable,n=e?this.plddtMetrics:null,o=l=>`${l.toFixed(1)}%`,r=Yn("bm-toggle-plddt-legend-btn",this.plddtColoring,"pLDDT coloring",()=>{this.emit("confidence-toggle",null)},!e),s=e?this.plddtColoring?"":"dimmed":"hidden",a=A`
      <div id="bm-plddt-legend" class="bm-card bm-plddt-legend ${s}"
           role="region" aria-label="pLDDT confidence legend">
        <div id="bm-plddt-global-row" class="bm-plddt-global"
             ?hidden=${!n}>
          <span>Overall global pLDDT:</span>
          <span id="bm-plddt-global-val" class="bm-plddt-global-val">${n?n.globalPlddt.toFixed(2):"--"}</span>
        </div>
        <div class="bm-plddt-legend-items">
          ${_i.map(l=>A`
            <div class="bm-plddt-legend-item">
              <span class="bm-plddt-legend-label">
                <span class="bm-plddt-swatch"
                      style="background-color: ${l.color};"></span>
                <span>${l.label} <span class="bm-plddt-range">${l.range}</span></span>
              </span>
              <span id=${l.id} class="bm-plddt-pct">${n?o(n[l.key]):""}</span>
            </div>`)}
        </div>
      </div>
    `;return this.renderSection("bm-section-confidence",A`Confidence`,a,{actions:r,hidden:!e})}renderAnnotationsSection(){let e=this.notes.length,n=A`
      <agys-button id="bm-clear-overlay-notes-btn" variant="danger"
              ?hidden=${e===0}
              @click=${()=>{this.emit("delete-all-annotations",null)}}>Delete All</agys-button>
      ${Yn("bm-annotations-switch",this.annotationsVisible,"annotations",()=>{this.emit("annotations-toggle",null)})}
    `,o=A`Selections (<span
        id="bm-annotations-count">${e}</span>)`,r=A`
      <bm-annotations-list .notes=${this.notes}
                           .annotationsVisible=${this.annotationsVisible}>
      </bm-annotations-list>
    `;return this.renderSection("bm-section-annotations",o,r,{actions:n,fill:!0})}};L.styles=Si`
    /*
     * Colors come from the shared --agys-* tokens (shell.css) and the
     * viewer's --bm-* tokens (template.ts); custom properties inherit
     * through this shadow root.
     */
    :host {
      position: relative;
      flex: 0 0 var(--bm-side-panel-used, var(--bm-side-panel-width, 300px));
      width: var(--bm-side-panel-used, var(--bm-side-panel-width, 300px));
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      min-height: 0;
      background: var(--agys-canvas);
      color: var(--agys-ink);
      border-left: 1px solid var(--agys-rule);
      font-family: var(--agys-font);
      font-size: 12px;
    }
    /*
     * Two independent selectors: the host when it carries [hidden], and any
     * shadow element that carries [hidden]. Each hides only itself. Needed
     * because our display rules would otherwise override the UA [hidden] rule.
     */
    :host([hidden]),
    [hidden] {
      display: none !important;
    }
    :host([docked]) {
      flex: 1 1 auto;
      width: auto;
      min-width: 0;
      border-left: 0;
    }
    .bm-side-panel {
      flex: 1 1 auto;
      min-height: 0;
      box-sizing: border-box;
      overflow-y: auto;
      overflow-x: hidden;
      padding: 12px 14px 16px;
      display: flex;
      flex-direction: column;
      gap: 20px;
      scrollbar-width: thin;
      scrollbar-color: var(--agys-card-edge) transparent;
    }
    /* 9px hit area centred on the 1px left hairline; widens to an accent
       grip on hover / focus / drag. */
    .bm-side-panel-resizer {
      position: absolute;
      top: 0;
      bottom: 0;
      left: -5px;
      width: 9px;
      z-index: 21;
      cursor: col-resize;
      touch-action: none;
      background: transparent;
      outline: none;
    }
    .bm-side-panel-resizer::before {
      content: "";
      position: absolute;
      top: 0;
      bottom: 0;
      left: 4px;
      width: 1px;
      background: transparent;
      transition: background-color 0.15s ease, width 0.15s ease,
        left 0.15s ease;
    }
    .bm-side-panel-resizer:hover::before,
    .bm-side-panel-resizer.dragging::before,
    .bm-side-panel-resizer:focus-visible::before {
      left: 3px;
      width: 3px;
      background: var(--agys-accent);
    }
    .bm-section {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .bm-section-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      min-height: 20px;
    }
    /* --agys-ink-faint fails AA contrast at this size, so this uses soft ink. */
    .bm-section-title {
      flex: 1 1 auto;
      min-width: 0;
      margin: 0;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.02em;
      text-transform: none;
      color: var(--agys-ink-soft);
    }
    /* The whole title is the collapse / expand button. Pulled left by the
       chevron's inset so the glyph lines up with the content below. */
    .bm-section-toggle {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      min-height: 24px;
      margin: 0 0 0 -4px;
      padding: 2px 6px 2px 0;
      border: none;
      border-radius: var(--agys-radius-sm);
      background: none;
      color: inherit;
      font: inherit;
      letter-spacing: inherit;
      text-transform: inherit;
      text-align: left;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .bm-section-toggle:hover {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }
    .bm-section-chevron {
      transition: transform 0.2s ease;
    }
    .bm-section.collapsed .bm-section-chevron {
      transform: rotate(-90deg);
    }
    .bm-section.collapsed > .bm-section-body {
      display: none;
    }
    .bm-section-body {
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    /*
     * A section that takes the panel height the others leave and scrolls its
     * body on its own, so a long body doesn't push the sections above it out
     * of view. No floor: when space runs out only its header stays.
     */
    .bm-section-fill {
      flex: 1 1 0;
      min-height: 0;
    }
    .bm-section-fill.collapsed {
      flex: 0 0 auto;
    }
    .bm-section-fill > .bm-section-body {
      flex: 1 1 0;
      min-height: 0;
      overflow-y: auto;
      overflow-x: hidden;
      scrollbar-width: thin;
      scrollbar-color: var(--agys-card-edge) transparent;
    }
    .bm-annotate-card {
      display: flex;
      flex-direction: column;
      gap: 12px;
      padding: 0;
      background: transparent;
      border: none;
      border-radius: 0;
    }
    .bm-annotate-card bm-selection-editor {
      padding-top: 0;
      border-top: none;
    }
    .bm-section-actions {
      display: flex;
      align-items: center;
      gap: 4px;
      flex-shrink: 0;
    }
    /* Layout wrapper only; draws no box. */
    .bm-card {
      display: flex;
      flex-direction: column;
      gap: 6px;
      padding: 0;
      background: none;
      border: none;
      border-radius: 0;
    }
    .bm-hint {
      font-size: 11px;
      line-height: 1.45;
      color: var(--agys-ink-soft);
    }
    .bm-section-toggle:focus-visible,
    .bm-chip-btn:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }

    /* The rigid domains legend - an inset tray. */
    .bm-domains-legend {
      padding: 6px 8px;
      font-size: 11px;
      max-height: 92px;
      overflow-y: auto;
      background: var(--agys-sunken);
      border: none;
      border-radius: var(--agys-radius-md);
      color: var(--agys-ink);
      scrollbar-width: thin;
      scrollbar-color: var(--agys-card-edge) transparent;
    }
    .bm-domains-title {
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      margin-bottom: 4px;
      color: var(--agys-ink-faint);
    }
    .bm-domain-item {
      display: flex;
      align-items: center;
      gap: 6px;
      margin-bottom: 3px;
      color: var(--agys-ink);
    }

    /*
     * ── Component chips ─────────────────────────────────────────────
     * The chips have no stroke, so two adjacent active chips merge below
     * the 4px gap.
     */
    .bm-chip-btn-group {
      display: flex;
      align-items: center;
      gap: 4px;
      flex-wrap: wrap;
    }
    .bm-chip-btn {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      height: var(--agys-control-h);
      padding: 0 10px;
      font-family: inherit;
      background: transparent;
      border: none;
      border-radius: 999px;
      color: var(--agys-ink-soft);
      font-size: 11.5px;
      font-weight: 500;
      line-height: 1;
      cursor: pointer;
      user-select: none;
      transition: background-color 0.15s ease, color 0.15s ease;
    }
    .bm-chip-btn:hover {
      color: var(--agys-ink);
      background: var(--agys-hover);
    }
    .bm-chip-btn.active {
      color: var(--agys-accent-ink);
      background: var(--agys-accent-soft);
      font-weight: 600;
    }
    .bm-chip-btn.unavailable,
    .bm-chip-btn.unavailable.active {
      opacity: 0.34;
      cursor: default;
      pointer-events: none;
      color: var(--agys-ink-faint);
      background: transparent;
      font-weight: 500;
    }
    .bm-chip-icon {
      margin-right: 0;
    }

    /* ── pLDDT confidence legend ───────────────────────────────────── */
    .bm-plddt-legend {
      font-size: 11px;
      transition: opacity 0.2s ease;
    }
    /* Coloring off: the stats stay readable, dimmed. */
    .bm-plddt-legend.dimmed {
      opacity: 0.55;
    }
    .bm-plddt-legend.hidden {
      display: none;
    }
    .bm-plddt-global {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 11px;
      color: var(--agys-ink-soft);
      padding-bottom: 0;
      margin-bottom: 8px;
      border-bottom: none;
      font-variant-numeric: tabular-nums;
    }
    .bm-plddt-global-val {
      font-family: var(--agys-font-mono);
      font-weight: 600;
      color: var(--agys-ink);
    }
    .bm-plddt-legend-items {
      display: flex;
      flex-direction: column;
      gap: 5px;
    }
    .bm-plddt-legend-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      line-height: 1.25;
      white-space: nowrap;
      color: var(--agys-ink);
    }
    .bm-plddt-legend-label {
      display: inline-flex;
      align-items: center;
      gap: 7px;
    }
    .bm-plddt-swatch {
      display: inline-block;
      width: 10px;
      height: 10px;
      border-radius: 3px;
      flex-shrink: 0;
      border: none;
      box-shadow: inset 0 0 0 1px var(--bm-swatch-edge);
    }
    .bm-plddt-range {
      color: var(--agys-ink-soft);
      opacity: 1;
      font-size: 10.5px;
      font-variant-numeric: tabular-nums;
    }
    .bm-plddt-pct {
      font-family: var(--agys-font-mono);
      font-weight: 600;
      font-size: 10.5px;
      font-variant-numeric: tabular-nums;
      color: var(--agys-ink-soft);
      opacity: 1;
    }


    @media (prefers-reduced-motion: reduce) {
      * {
        transition-duration: 0.01ms !important;
        animation-duration: 0.01ms !important;
      }
    }
  `,m([F()],L.prototype,"representation",2),m([F({attribute:!1})],L.prototype,"components",2),m([F({attribute:!1})],L.prototype,"availableComponents",2),m([F({attribute:!1})],L.prototype,"domains",2),m([F({type:Boolean})],L.prototype,"plddtAvailable",2),m([F({type:Boolean,reflect:!0})],L.prototype,"docked",2),m([F({attribute:!1})],L.prototype,"plddtMetrics",2),m([F({type:Boolean})],L.prototype,"plddtColoring",2),m([F({type:Boolean})],L.prototype,"annotationsVisible",2),m([F({attribute:!1})],L.prototype,"notes",2),m([F({attribute:!1})],L.prototype,"selection",2),m([F()],L.prototype,"granularity",2),m([F({type:Number})],L.prototype,"width",2),m([Wn()],L.prototype,"collapsed",2),m([Wn()],L.prototype,"dragging",2),L=m([Ri("bm-side-panel")],L);function Qn(i,t){let e="M19 3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h9l7-7V5a2 2 0 0 0-2-2z",n="M14 21v-5a2 2 0 0 1 2-2h5";return i?T`<svg viewBox="0 0 24 24" aria-hidden="true">
      <path d=${e} style="fill: ${i}" stroke="#fff" stroke-width="0.8"/>
      <path d=${n} fill=${t??i} stroke="#fff" stroke-width="0.5"/>
      <line x1="8" y1="9" x2="14" y2="9" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>
      <line x1="8" y1="13" x2="12" y2="13" stroke="#fff" stroke-width="1.5" stroke-linecap="round"/>
    </svg>`:T`<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"
      fill="none" stroke="currentColor" stroke-width="1.8"
      stroke-linecap="round" stroke-linejoin="round">
    <path d=${e}/>
    <path d=${n}/>
    <line x1="8" y1="9" x2="14" y2="9"/>
    <line x1="8" y1="13" x2="12" y2="13"/>
  </svg>`}import{customElement as Ai,property as Li}from"lit/decorators";var Ni=3e3,de=class extends q{constructor(){super(...arguments);this.message="";this.timer=null}disconnectedCallback(){super.disconnectedCallback(),this.timer!==null&&this.clear()}show(e,{busy:n=!1}={}){this.cancelTimer(),this.message=e,!(!e||n)&&(this.timer=setTimeout(()=>{this.timer=null,this.message===e&&(this.message="")},Ni))}clear(){this.cancelTimer(),this.message=""}cancelTimer(){this.timer!==null&&(clearTimeout(this.timer),this.timer=null)}render(){return T`<div class="status" role="status" part="status" title=${this.message||I}>${this.message}</div>`}};de.styles=U`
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
  `,m([Li({type:String})],de.prototype,"message",2),de=m([Ai("agys-status")],de);function eo(){return T`
    <style>
      /* Viewer-local tokens. */
      :root,
      .biomolecular-viewer-root {
        /* The Mol* stage (3D viewport + sequence area) uses the host chat
           input box surface (--card), falling back to the AGYS card. */
        --bm-stage: var(--card, var(--agys-card));
        --bm-accent-line: color-mix(in srgb, var(--agys-accent) 30%, transparent);
        /* Annotation layer — #ff4fa8 is the reserved 3D ribbon hue */
        --bm-annot: #ff4fa8;
        --bm-annot-ink: #c2417a;
        /* Text on a saturated annotation or selection fill. */
        --bm-on-annot: #ffffff;
        /* Residues selected or focused in the Mol* sequence track. */
        --bm-seq-selected: #e91e63;
        --bm-pin-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
        /* AlphaFold pLDDT confidence bands. */
        --bm-plddt-vhigh: #0053d6;
        --bm-plddt-conf: #65cbf3;
        --bm-plddt-low: #ffdb13;
        --bm-plddt-vlow: #ff7d45;
        /* Edge on small color swatches, readable in both modes. */
        --bm-swatch-edge: rgba(128, 128, 128, 0.35);

        /* Metrics */
        /*
         * Sequence track sizing. Mol* builds its layout from absolutely
         * positioned sibling regions, so the boundary between the track and
         * the viewport below cannot be derived - it has to be stated. These
         * tokens are the single source for the track and the viewport edge.
         *
         * The track is a border-box, so its height must carry the gutters or
         * they get subtracted from the sequence area instead of added around
         * it - --bm-seq-track-h adds the gutter to both sides so the content
         * box is exactly --bm-seq-content-h.
         *
         * Sequence area height. A line is 21.4px (14px base x 85% x 180%),
         * and the strip loses 25px to the selector row and 10px to Mol*'s top
         * padding, so visible lines = (this - 35) / 21.4.
         *
         * 125px gives 4.2 lines. The fraction is deliberate: a sliver of the
         * next line is what tells you the strip scrolls.
         */
        --bm-seq-content-h: 125px;
        --bm-seq-gutter: 2px;
        --bm-seq-track-h: calc(
            var(--bm-seq-content-h) + var(--bm-seq-gutter) * 2);
        /*
         * Clearance between the top hairline and the "Sequence of" selector
         * row. Applied as a margin on that row only, with the strip below
         * shifted down by the same amount so the two never overlap.
         */
        --bm-seq-select-gap: 2px;
      }

      [data-theme='dark'] .biomolecular-viewer-root {
        --bm-annot-ink: #ff9ccd;
      }

      /* ── Layout shell ───────────────────────────────────────────────── */
      .biomolecular-viewer-root {
        display: flex;
        flex-direction: column;
        width: 100%;
        height: 100%;
        position: relative;
        overflow: hidden;
        background: var(--agys-canvas);
        color: var(--agys-ink);
        font-family: var(--agys-font);
      }
      .bm-viewer-target,
      .bm-viewer-target .msp-plugin,
      .bm-viewer-target .msp-layout,
      .bm-viewer-target .msp-layout-main,
      .bm-viewer-target .msp-layout-region,
      .bm-viewer-target .msp-viewport,
      .bm-viewer-target .msp-viewport-wrapper,
      .bm-viewer-target .msp-viewport-host3d,
      .bm-viewer-target .msp-canvas3d,
      .bm-viewer-target canvas {
        background-color: var(--bm-stage) !important;
      }
      /*
       * Mol* puts a 1px #31374a border on all four sides of the layout
       * container. Only the top edge is kept, as the divider under the
       * toolbar.
       */
      .bm-viewer-target .msp-plugin .msp-layout-standard {
        border: none;
        border-top: 1px solid var(--agys-rule);
      }
      .bm-viewer-target {
        flex: 1 1 0%;
        display: flex;
        flex-direction: column;
        position: relative;
        min-height: 0;
        min-width: 0;
        overflow: hidden;
      }
      /* The closed "Show sequence" bar stacked on the Mol* viewport. */
      .bm-stage-col {
        flex: 1 1 0%;
        display: flex;
        flex-direction: column;
        position: relative;
        min-height: 0;
        min-width: 0;
        overflow: hidden;
        background: var(--bm-stage);
      }
      /* The 3D viewport and, to its right, the controls panel. */
      .bm-main-row {
        flex: 1 1 0%;
        display: flex;
        flex-direction: row;
        position: relative;
        min-height: 0;
        overflow: hidden;
        /* Set by <bm-side-panel> as it is resized. */
        --bm-side-panel-width: 300px;
        /* What is drawn: the chosen width, capped so at least 200px of the
           viewport stays visible if the sidecar has since narrowed.
           Percentages resolve against the row at each use site. */
        --bm-side-panel-used: min(
          var(--bm-side-panel-width),
          max(220px, 100% - 200px)
        );
      }
      .bm-main-row.bm-resizing {
        cursor: col-resize;
        user-select: none;
      }

      .bm-control-panel {
        flex-shrink: 0;
        position: relative;
        z-index: 10;
        background: transparent;
        padding: 8px 10px 6px;
      }

      .biomolecular-module {
        display: flex;
        flex-direction: column;
        gap: 4px;
        font-size: 12px;
        font-family: var(--agys-font);
        color: var(--agys-ink);
      }
      .bm-toolbar-row {
        display: flex;
        flex-direction: row;
        align-items: center;
        gap: 4px;
        flex-wrap: nowrap;
        min-width: 0;
      }
      .biomolecular-module label {
        font-size: 11px;
        font-weight: 500;
        color: var(--agys-ink-soft);
        white-space: nowrap;
      }

      /* Shared focus ring */
      .biomolecular-module select:focus-visible,
      .biomolecular-module input:focus-visible,
      .bm-sequence-collapse-header:focus-visible,
      .msp-layout-top .msp-sequence-select .bm-sequence-hide-btn:focus-visible {
        outline: 2px solid var(--agys-accent);
        outline-offset: 2px;
        border-radius: var(--agys-radius-sm);
      }

      /* ── Structure selector (borderless until touched) ──────────────── */
      .bm-field {
        position: relative;
        display: inline-flex;
        align-items: center;
        min-width: 0;
        flex: 0 1 auto;
      }
      .bm-field::after {
        content: "";
        position: absolute;
        right: 10px;
        top: 50%;
        width: 5px;
        height: 5px;
        border-right: 1.5px solid var(--agys-ink-faint);
        border-bottom: 1.5px solid var(--agys-ink-faint);
        transform: translateY(-72%) rotate(45deg);
        pointer-events: none;
      }
      .biomolecular-module select {
        appearance: none;
        -webkit-appearance: none;
        height: var(--agys-control-h);
        max-width: 260px;
        min-width: 130px;
        width: 100%;
        padding: 0 26px 0 9px;
        background: var(--agys-sunken);
        color: var(--agys-ink);
        border: 1px solid transparent;
        border-radius: var(--agys-radius-sm);
        font-family: var(--agys-font);
        font-size: 12px;
        font-weight: 500;
        line-height: var(--agys-control-h);
        text-overflow: ellipsis;
        cursor: pointer;
        outline: none;
        transition: background-color 0.15s ease, border-color 0.15s ease;
      }
      .biomolecular-module select:hover {
        background: var(--agys-hover);
      }
      .biomolecular-module select:focus {
        border-color: var(--bm-accent-line);
      }
      /* Native popups paint outside our surface, so give them real colors. */
      .biomolecular-module select option {
        background-color: var(--agys-paper);
        color: var(--agys-ink);
      }
      .biomolecular-module input[type="text"],
      .biomolecular-module input[type="number"] {
        height: var(--agys-control-h);
        background: var(--agys-sunken);
        color: var(--agys-ink);
        border: 1px solid transparent;
        border-radius: var(--agys-radius-sm);
        padding: 0 9px;
        font-family: var(--agys-font);
        font-size: 12px;
        outline: none;
      }
      .biomolecular-module input[type="text"]:focus,
      .biomolecular-module input[type="number"]:focus {
        border-color: var(--bm-accent-line);
        background: var(--agys-paper);
      }

      /*
       * Status text: fills the remaining space and truncates to one line.
       */
      .bm-status-bar {
        flex: 1 1 0;
      }

      /* ── Hide PDBe structure tools & controls overlay (comprehensive) ── */
      .msp-layout-controls,
      .msp-control-panel,
      .msp-btn-screenshot,
      .msp-screenshot-viewport-controls,
      .msp-state-snapshot-viewport-controls,
      #bm-viewer-target button[title="Screenshot / State Snapshot"],
      #bm-viewer-target button[title*="Screenshot"] {
        display: none !important;
      }
      .bm-viewer-target .msp-layout-region-left,
      .bm-viewer-target .msp-layout-region-right,
      .bm-viewer-target .msp-layout-left,
      .bm-viewer-target .msp-layout-right,
      .bm-viewer-target .msp-settings-control {
        display: none !important;
      }
      /* Clicks select residues without Mol*'s selection mode (see
         selectFromClick in viewer.ts), so its toggle is hidden. */
      .msp-viewport-controls button[title="Toggle Selection Mode"] {
        display: none !important;
      }
      /* Mol*'s selection toolbar (granularity, set operations, brush and
         theme dialogs) stays hidden: the side panel's Selection section
         offers the picking level (elements/bm-selection-list.ts). */
      .msp-selection-viewport-controls {
        display: none !important;
      }

      /* ── Mol* viewport controls (ghost treatment) ───────────────────── */
      .msp-viewport-top-left-controls,
      .pdbemolstar-viewport-top-center-controls {
        z-index: 10;
      }
      .msp-viewport-top-left-controls button,
      .msp-viewport-top-left-controls .msp-btn {
        background-color: var(--agys-sunken) !important;
        color: var(--agys-ink) !important;
        border: none !important;
        border-radius: var(--agys-radius-sm) !important;
        font-family: var(--agys-font) !important;
      }
      .msp-viewport-top-left-controls button:hover,
      .msp-viewport-top-left-controls .msp-btn:hover {
        background-color: var(--agys-hover) !important;
        color: var(--agys-ink) !important;
      }
      /* Ensure color swatches keep their inline background styles */
      .msp-btn-color-swatch,
      .msp-color-swatch {
        border-radius: 4px;
        min-width: 16px;
        min-height: 16px;
      }

      /* ── Mol* residue info, hover tooltips & toasts ─────────────────── */
      .msp-highlight-info {
        background: var(--agys-paper) !important;
        color: var(--agys-ink) !important;
        border: none !important;
        border-radius: var(--agys-radius-md) !important;
        box-shadow: var(--agys-lift-1) !important;
        font-family: var(--agys-font) !important;
      }
      .msp-highlight-info-hr {
        background-color: var(--agys-card-edge) !important;
      }
      .msp-highlight-info-additional {
        color: var(--agys-accent-ink) !important;
      }
      .msp-toast-container .msp-toast-entry {
        background: var(--agys-paper) !important;
        color: var(--agys-ink) !important;
        border: none !important;
        border-radius: var(--agys-radius-md) !important;
        box-shadow: var(--agys-lift-2) !important;
      }
      .msp-toast-container .msp-toast-entry .msp-toast-title {
        background: var(--agys-sunken) !important;
        color: var(--agys-ink) !important;
      }
      .msp-toast-container .msp-toast-entry .msp-toast-message {
        color: var(--agys-ink) !important;
      }

      /* ── Mol* sequence track ──────────────────────────────────────── */
      .msp-layout-top,
      .msp-layout-top .msp-layout-region,
      .msp-layout-top .msp-layout-static,
      .msp-layout-top .msp-scrollable,
      .msp-layout-top .msp-scrollable-container,
      .msp-layout-top .msp-sequence,
      .msp-layout-top .msp-sequence-wrapper,
      .msp-layout-top .msp-sequence-wrapper-non-empty {
        background-color: var(--bm-stage) !important;
      }
      .msp-layout-top {
        position: absolute !important;
        left: 0 !important;
        right: 0 !important;
        top: 0 !important;
        width: 100% !important;
        height: var(--bm-seq-track-h) !important;
        z-index: 10 !important;
        box-sizing: border-box;
        color: var(--agys-ink) !important;
        /*
         * This padding does NOT inset the sequence content: Mol*'s
         * .msp-layout-static child is absolutely positioned against the
         * padding box. The visible clearance under the top hairline comes
         * from --bm-seq-select-gap on the selector row instead.
         */
        padding: var(--bm-seq-gutter) 0;
        /*
         * Mol* puts border-bottom: 1px solid #31374a on this element in every
         * layout variant. Recolored to the same --agys-rule as the top
         * hairline on .msp-layout-standard, so the pair match.
         */
        border-bottom: 1px solid var(--agys-rule) !important;
      }
      .msp-layout-top * {
        box-sizing: border-box;
      }
      /*
       * Mol* pads this wrapper 10px 10px 3px 10px. The trailing 3px is zeroed
       * so both ends of the strip come purely from --bm-seq-gutter. The 10px
       * top is untouched: residue numbers are drawn at top: -1.1em, above
       * their letters, so they clip if it is tightened.
       */
      .msp-layout-top .msp-sequence-wrapper {
        padding-bottom: 0 !important;
      }
      .msp-layout-hide-top .msp-layout-top,
      [data-sequence-hidden] .msp-layout-top {
        display: none !important;
      }
      /*
       * The viewport starts where the track ends. Mol* pins this at a literal
       * 100px matching its own stock track, so it is restated from the same
       * token. While the track is hidden (viewer.ts sets
       * data-sequence-hidden on the root) the viewport fills its space.
       */
      .msp-layout-main {
        top: var(--bm-seq-track-h) !important;
        left: 0 !important;
        right: 0 !important;
      }
      .msp-layout-hide-top .msp-layout-main,
      [data-sequence-hidden] .msp-layout-main {
        top: 0 !important;
      }

      /* Sequence toolbar & controls */
      .msp-layout-top .msp-control-row,
      .msp-layout-top .msp-sequence-select {
        background-color: transparent !important;
        color: var(--agys-ink) !important;
        border-bottom: none !important;
      }
      .msp-layout-top label,
      .msp-layout-top .msp-control-row span,
      .msp-layout-top .msp-sequence-select span {
        color: var(--agys-ink-soft) !important;
        background-color: transparent !important;
        cursor: default !important;
        user-select: none;
      }
      /*
       * Mol* lays this row out as inline-block children with no margin, so the
       * only separation between adjacent dropdowns is collapsed whitespace,
       * which can render as zero. Flex with an explicit gap makes the
       * separation real and matches the 4px used by every other control group.
       *
       * Height stays at Mol*'s 24px: Mol* positions the strip at a hardcoded
       * top: 25px derived from this row, so resizing it would push the strip
       * over the dropdowns.
       */
      .msp-layout-top .msp-sequence-select {
        display: flex;
        align-items: center;
        gap: 4px;
        padding-right: 8px;
        margin-top: var(--bm-seq-select-gap) !important;
      }
      /* The row starts --bm-seq-select-gap lower, so the strip moves too. */
      .msp-layout-top .msp-sequence-wrapper-non-empty {
        top: calc(25px + var(--bm-seq-select-gap)) !important;
      }
      .msp-layout-top .msp-sequence-select > select {
        flex: 0 0 auto;
      }
      .msp-layout-top select {
        background-color: var(--agys-sunken) !important;
        color: var(--agys-ink) !important;
        border: 1px solid transparent !important;
        border-radius: var(--agys-radius-sm) !important;
        font-family: var(--agys-font) !important;
        /* Mol*'s defaults differ; match the toolbar select (12px / 500). */
        font-size: 12px !important;
        font-weight: 500 !important;
        cursor: pointer !important;
      }
      .msp-layout-top select:hover {
        background-color: var(--agys-hover) !important;
      }

      /* Sequence residue letters & interactions */
      /*
       * Mol* defaults to a serif Courier face; use the system monospace so
       * residues stay column-aligned but match the rest of the UI.
       */
      .msp-layout-top .msp-sequence-wrapper,
      .msp-layout-top .msp-sequence-wrapper span {
        font-family: var(--agys-font-mono) !important;
      }
      .msp-layout-top .msp-sequence-wrapper span:not(.msp-sequence-marker):not(.msp-sequence-number) {
        color: var(--agys-ink);
        font-weight: 500;
      }
      .msp-layout-top .msp-sequence-wrapper span:not(.msp-sequence-marker):not(.msp-sequence-number):hover,
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-highlight {
        background-color: var(--bm-annot) !important;
        color: var(--bm-on-annot) !important;
        border-radius: 3px !important;
        font-weight: 700 !important;
        cursor: pointer !important;
      }
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-selected,
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-select,
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-focused,
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-focus {
        background-color: var(--bm-seq-selected) !important;
        color: var(--bm-on-annot) !important;
        border-radius: 3px !important;
        font-weight: 700 !important;
      }
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-marker,
      .msp-layout-top .msp-sequence-wrapper .msp-sequence-number {
        color: var(--agys-accent-ink) !important;
        font-family: var(--agys-font-mono) !important;
        font-weight: 600 !important;
      }
      .msp-layout-top .msp-icon,
      .msp-layout-top button {
        color: var(--agys-ink-soft) !important;
      }

      /* ── Scrollbars (uniform, hairline-toned) ───────────────────────── */
      .msp-layout-top,
      .msp-layout-top .msp-sequence-wrapper {
        scrollbar-width: thin;
        scrollbar-color: var(--agys-card-edge) transparent;
      }
      .msp-layout-top ::-webkit-scrollbar {
        width: 6px;
        height: 6px;
        background-color: transparent;
      }
      .msp-layout-top ::-webkit-scrollbar-track {
        background-color: transparent;
      }
      .msp-layout-top ::-webkit-scrollbar-thumb {
        background-color: var(--agys-card-edge) !important;
        border-radius: 3px;
      }
      .msp-layout-top ::-webkit-scrollbar-thumb:hover {
        background-color: var(--agys-ink-faint) !important;
      }

      /* ── Sequence show / hide ───────────────────────────────────────────
         Open: Mol*'s row reads "Hide sequence of [structure] [chain]" (the
         .bm-sequence-hide-btn built in viewer.ts). Closed: the
         #bm-sequence-header row stands in for it and reads "Show sequence". */
      .bm-sequence-collapse-header {
        display: flex;
        align-items: center;
        flex-shrink: 0;
        gap: 2px;
        width: 100%;
        height: var(--agys-control-h);
        box-sizing: border-box;
        padding: 0 8px 0 8px;
        background: var(--bm-stage);
        border: none;
        border-top: 1px solid var(--agys-rule);
        color: var(--agys-ink-soft);
        font-family: var(--agys-font);
        font-size: 12px;
        font-weight: 500;
        line-height: 1;
        text-align: left;
        white-space: nowrap;
        cursor: pointer;
        user-select: none;
        transition: background-color 0.15s ease, color 0.15s ease;
      }
      .bm-sequence-collapse-header[hidden] {
        display: none;
      }
      .bm-sequence-collapse-header:hover {
        background: linear-gradient(var(--agys-hover), var(--agys-hover)),
            var(--bm-stage);
        color: var(--agys-ink);
      }
      .bm-sequence-collapse-arrow {
        display: inline-block;
        line-height: 1;
      }
      /* "Hide sequence of", in place of Mol*'s "Sequence of" label. */
      .msp-layout-top .msp-sequence-select .bm-sequence-hide-btn {
        display: inline-flex;
        align-items: center;
        flex: 0 0 auto;
        gap: 2px;
        height: 24px;
        /* Margin, not padding: the gap sits outside the hover fill. */
        margin-left: 1px !important;
        padding: 0 8px 0 2px;
        border: none;
        border-radius: var(--agys-radius-sm);
        background: transparent !important;
        color: var(--agys-ink-soft) !important;
        font-family: var(--agys-font);
        /* One type spec for every control in the toolbar and sequence row:
           12px / 500. Important because Mol*'s row rules would otherwise win. */
        font-size: 12px !important;
        font-weight: 500 !important;
        line-height: 24px;
        white-space: nowrap;
        vertical-align: middle;
        cursor: pointer !important;
        transition: background-color 0.15s ease, color 0.15s ease;
      }
      .msp-layout-top .msp-sequence-select .bm-sequence-hide-btn span {
        color: inherit !important;
        cursor: pointer !important;
      }
      .msp-layout-top .msp-sequence-select .bm-sequence-hide-btn:hover {
        background: var(--agys-hover) !important;
        color: var(--agys-ink) !important;
      }

      /* ── 3D pin markers & tooltips ──────────────────────────────────── */
      .bm-pin {
        position: absolute;
        transform: translate(-50%, -50%);
        line-height: 1;
        cursor: pointer;
        filter: drop-shadow(var(--bm-pin-shadow));
        transition: opacity 0.2s, width 0.15s ease, height 0.15s ease;
        opacity: 0;
        user-select: none;
        width: 24px;
        height: 24px;
        pointer-events: auto;
      }
      .bm-pin-tooltip {
        position: absolute;
        bottom: calc(100% + 8px);
        left: 50%;
        transform: translateX(-50%);
        background: var(--agys-paper);
        color: var(--agys-ink);
        border: none;
        border-radius: var(--agys-radius-lg);
        padding: 10px 13px;
        font-family: var(--agys-font);
        font-size: 12px;
        line-height: 1.5;
        white-space: normal;
        width: max-content;
        max-width: 360px;
        min-width: 220px;
        pointer-events: none;
        opacity: 0;
        transition: opacity 0.15s;
        box-shadow: var(--agys-lift-2);
        z-index: 100;
      }
      .bm-pin:hover .bm-pin-tooltip {
        opacity: 1;
      }
      /* The label takes the note's own color (set per pin by viewer.ts). */
      .bm-pin-label {
        font-family: var(--agys-font-mono);
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.02em;
        color: var(--bm-note-color, var(--bm-annot-ink));
        margin-bottom: 3px;
      }
      .bm-pin-note-text {
        color: var(--agys-ink);
        white-space: pre-wrap;
        word-break: break-word;
      }
      .bm-pin-note-text.empty {
        font-style: italic;
        color: var(--agys-ink-faint);
        opacity: 1;
      }
      .bm-tooltip-arrow {
        position: absolute;
        bottom: -5px;
        left: 50%;
        transform: translateX(-50%);
        width: 0;
        height: 0;
        border-left: 6px solid transparent;
        border-right: 6px solid transparent;
        border-top: 6px solid var(--agys-paper);
      }
      .bm-pin-overlay {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        pointer-events: none;
        z-index: 5;
      }

      .bm-error:not([empty]) {
        margin-top: var(--agys-space-2);
      }

      /* ── Viewport icon column ───────────────────────────────────────────
         Our own Reset zoom (with its camera menu) and the panel toggle
         (Mol*'s are hidden). They float over the structure, so they keep a
         fill and the lift-1 shadow to stay legible over any structure color. */
      /*
       * Each Mol* button group carries a background in Mol*'s own (dark) skin
       * color, which shows through the gaps between our buttons in light mode.
       */
      .msp-viewport-controls .msp-semi-transparent-background {
        display: none !important;
      }
      /* Every Mol* viewport button is turned off, so its empty column would
         only push our strip down. */
      .msp-viewport-controls-buttons {
        display: none !important;
      }
      .bm-viewport-custom-controls {
        display: flex;
        flex-direction: column;
        gap: 4px;
        margin-top: 0;
        width: var(--agys-control-h);
        z-index: 12;
        pointer-events: auto;
      }
      .biomolecular-viewer-root > .bm-viewport-custom-controls {
        position: absolute;
        top: 160px;
        right: 10px;
      }
      /* Before a structure is loaded Mol* has no viewport controls yet: the
         strip waits in the viewer area's top-right corner, beside the side
         panel (see mountViewportCustomControls). */
      .bm-viewer-target > .bm-viewport-custom-controls {
        position: absolute;
        top: 10px;
        right: 10px;
      }
      .bm-viewport-ctrl-btn {
        border-radius: var(--agys-radius-sm);
        background-color: color-mix(in srgb, var(--agys-paper) 88%, transparent);
        box-shadow: var(--agys-lift-1), inset 0 0 0 1px var(--agys-card-edge);
        transition: background-color 0.15s ease;
      }
      .bm-viewport-ctrl-btn:hover {
        background-color: var(--agys-paper);
      }
      /* The panel toggle always reads as on while the side panel is open. */
      .bm-viewport-ctrl-btn.bm-panel-toggle {
        --agys-ink-soft: var(--agys-accent-ink);
        --agys-ink: var(--agys-accent-ink);
        background-color: color-mix(in srgb, var(--agys-paper) 82%, var(--agys-accent) 18%);
      }
      .bm-viewport-ctrl-btn.bm-panel-toggle:hover {
        background-color: color-mix(in srgb, var(--agys-paper) 74%, var(--agys-accent) 26%);
      }
      /*
       * Reset zoom, with the camera menu (Reset zoom / Orient axes / Reset
       * axes) beside it, as Mol*'s Reset Zoom had. Mol*'s menu only opened on
       * mouse hover; this one also opens on keyboard focus (tracked via
       * .keyboard-focus, since a mouse click leaves focus on the button), so
       * keyboard users reach it by tabbing past Reset zoom. Escape hides it
       * until the pointer or focus leaves (see wireCameraMenu).
       */
      .bm-camera-controls {
        position: relative;
        display: flex;
        flex-direction: column;
      }
      .bm-camera-controls[hidden] {
        display: none;
      }
      .bm-camera-menu {
        position: absolute;
        top: 0;
        right: 100%;
        /* Bridges the gap to the button, so the pointer can move across. */
        padding-right: 4px;
        visibility: hidden;
        opacity: 0;
        transition: opacity 0.15s ease, visibility 0.15s ease;
      }
      .bm-camera-controls:not(.dismissed):hover .bm-camera-menu,
      .bm-camera-controls.keyboard-focus:not(.dismissed) .bm-camera-menu {
        visibility: visible;
        opacity: 1;
      }
      .bm-camera-menu-card {
        display: flex;
        flex-direction: column;
        align-items: stretch;
        min-width: 120px;
        padding: 4px;
        background: var(--agys-paper);
        border-radius: var(--agys-radius-md);
        box-shadow: var(--agys-lift-2), inset 0 0 0 1px var(--agys-card-edge);
      }
      /* Left-aligned rows, as in Mol*'s menu. */
      .bm-camera-menu-card agys-button {
        --agys-button-justify: flex-start;
      }

      @media (prefers-reduced-motion: reduce) {
        .biomolecular-viewer-root *,
        .bm-pin,
        .bm-pin-tooltip {
          transition-duration: 0.01ms !important;
          animation-duration: 0.01ms !important;
        }
      }
    </style>

    <div class="biomolecular-viewer-root">
      <div id="biomolecular-control-panel" class="bm-control-panel">
        <div class="biomolecular-module">
          <div class="bm-toolbar-row">
            <div class="bm-field">
              <select id="bm-workspace-select" aria-label="Structure file">
                <option value="">-- No files --</option>
              </select>
            </div>
            <agys-button
              id="bm-refresh-files-btn"
              variant="ghost"
              icon-only
              leading-icon="refresh"
              label="Refresh file list"
              tooltip="Refresh file list"
            ></agys-button>
            <input
              type="file"
              id="bm-local-file-input"
              accept=".pdb,.cif,.mmcif,.ent"
              style="display: none"
            />
            <agys-button
              id="bm-local-file-btn"
              variant="ghost"
              leading-icon="upload_file"
              tooltip="Upload local PDB/CIF file from disk"
            >
              Upload
            </agys-button>
            <agys-status id="bm-status-bar" class="bm-status-bar"></agys-status>
          </div>
        </div>

        <agys-alert id="bm-error" class="bm-error"></agys-alert>
      </div>
      <div class="bm-main-row">
        <div class="bm-stage-col">
          <button
            id="bm-sequence-header"
            class="bm-sequence-collapse-header"
            type="button"
            title="Show the sequence panel"
            aria-expanded="true"
            hidden
          >
            <agys-icon class="bm-sequence-collapse-arrow" name="expand_more"></agys-icon>
            <span class="bm-sequence-title">Show sequence</span>
          </button>
          <div id="bm-viewer-target" class="bm-viewer-target"></div>
        </div>
        <bm-side-panel id="bm-side-panel"></bm-side-panel>
      </div>
      <div id="bm-viewport-custom-controls" class="bm-viewport-custom-controls">
        <div id="bm-camera-controls" class="bm-camera-controls" hidden>
          <agys-button
            id="bm-reset-zoom-btn"
            class="bm-viewport-ctrl-btn"
            variant="ghost"
            icon-only
            leading-icon="autorenew"
            label="Reset zoom"
            tooltip="Reset zoom"
          ></agys-button>
          <div class="bm-camera-menu" role="group" aria-label="Camera">
            <div class="bm-camera-menu-card">
              <agys-button
                id="bm-menu-reset-zoom-btn"
                variant="ghost"
                tooltip="Set camera zoom to fit the visible scene into view"
              >Reset zoom</agys-button>
              <agys-button
                id="bm-orient-axes-btn"
                variant="ghost"
                tooltip="Align principal component axes of the loaded structures to the screen axes (“lay flat”)"
              >Orient axes</agys-button>
              <agys-button
                id="bm-reset-axes-btn"
                variant="ghost"
                tooltip="Align Cartesian axes to the screen axes"
              >Reset axes</agys-button>
            </div>
          </div>
        </div>
        <agys-button
          id="bm-toggle-panel-btn"
          class="bm-viewport-ctrl-btn bm-panel-toggle"
          variant="ghost"
          icon-only
          leading-icon="right_panel_close"
          label="Hide the controls panel"
          tooltip="Hide the controls panel"
          .expanded=${!0}
        ></agys-button>
      </div>
    </div>
  `}var $i=1e3,Pt=Object.freeze([]);function Ii(i){switch(i){case"cartoon":return"cartoon";case"stick":return"ball-and-stick";case"sphere":return"spacefill";case"surface":return"gaussian-surface";case"line":return"line";default:return i}}function to(i){let t=".user_uploaded/",e=i.startsWith(t)?i.slice(t.length):i,n=e.split("/");if(n.length<2)return e;let o=n[n.length-1],r=o.lastIndexOf("."),s=r>0?o.slice(0,r):o;return n[n.length-2].toLowerCase()!==s.toLowerCase()?e:[...n.slice(0,-2),o].join("/")}function Hi(i,t){let e=He(t);if(!e)return-1;let n=i.map(He),o=n.indexOf(e);if(o>=0)return o;let r=-1,s=0;return n.forEach((a,l)=>{if(a===""||!(a.endsWith("/"+e)||e.endsWith("/"+a)))return;let c=Math.min(a.length,e.length);c>s&&(r=l,s=c)}),r}var oo="bm-side-panel-open",Oi=20,Di=150,qi="Select residues first",Vi="Note saved",Fi="Scanning conversation for structure files\u2026",Ui="-- Select a file --",Bi="-- No structure files in this conversation --";function zi(){try{return window.localStorage?.getItem(oo)!=="false"}catch{return!0}}function Ki(i){try{window.localStorage?.setItem(oo,String(i))}catch{}}var no={r:255,g:105,b:180};function ji(i){return{path:i,source:"workspace",id:null,uniprot_id:null,filename:null,url:null}}var Be=class{viewer=null;currentId=null;loadedRevision=void 0;currentSource="";currentConvId=null;container=null;currentStructureUrl="";currentFormat="pdb";currentPreset="cartoon";currentWorkspacePath="";currentAnnotations=null;userNotes=[];viewerTarget=null;panelEl=null;pinOverlay=null;pinAnimFrame=null;renderedNotesKey=null;context=null;renderUserNotes=null;annotationsVisible=!1;plddt=new Me({getViewer:()=>this.viewer,getPanel:()=>this.sidePanel(),isMounted:()=>this.isMounted,mountControls:()=>this.mountViewportCustomControls(),onLegendToggled:async()=>{let t=this.loadedKey;await this.setStyle(this.currentPreset||"cartoon"),await this.sendStructurePatch({confidence:this.plddt.legendVisible},t)}});sequencePanelVisible=!0;sequenceRowObserver=null;sidePanelOpen=zi();wiredPanels=new WeakSet;wiredCameraElements=new WeakSet;panelStatus=void 0;lastPaintedRibbons=[];pluginSubs=[];customControlsEl=null;components={...$e};lastState={};loadedKey="";get sceneSelections(){return this.sceneSelectionsValue}set sceneSelections(t){this.sceneSelectionsValue=t,this.updateSidePanelNotes()}sceneSelectionsValue=[];idFloor=1;sceneHighlights=[];observedHighlights=[];userHighlightDebounceTimer=null;eventSuppressionDepth=0;selectedRanges=[];postedSelectedRanges="[]";selectedRangesDebounceTimer=null;chainResidueCache=null;moduleHost=new Re({context:{plddt:t=>this.plddtOf(t),notifyAgent:t=>this.context?.notify(t)},logPrefix:"[BiomolecularViewer]",getState:()=>this.lastState,applyPatch:t=>{let e=this.lastState,n=this.sendTrackedPatch(t),o=this.lastState;n.catch(r=>{console.warn("[BiomolecularViewer] failed to save module data",r),this.lastState===o&&(this.lastState=e,this.moduleHost.observe(this.lastState));let s=r instanceof Error?r.message:String(r),a=new K("Could not save module state.",s);this.reconcilePhase==="unsettled"?this.earlyModuleError=a:this.container?.dispatchEvent(a)})},isSettled:()=>this.reconcilePhase==="settled",onModuleError:(t,e,n)=>this.reportModuleError(t,e,n)});settledStateKey=null;reconcilePhase="unsettled";renderedStructureKey="";earlyModuleError=null;plddtCache=null;constructor(t){t&&(this.context=t,this.currentConvId=t.getConversationId())}stateUpdated(t){this.lastState=t,this.getStateKey(t)===this.settledStateKey&&this.moduleHost.observe(t)}getStateKey(t){let e=Ie(t);return JSON.stringify({convId:this.context?.getConversationId()??this.currentConvId,id:t.id,path:t.path,filename:t.filename,uniprot_id:t.uniprot_id,url:t.url,source:t.source,revision:t.revision,style:e.style,components:e.components,selections:ct(t),annotations:e.annotations,confidence:e.confidence})}sendStatePatch(t){return this.context?this.context.postState(t):Promise.resolve()}sendTrackedPatch(t){return Object.keys(t).length===0?Promise.resolve():(this.lastState=be(this.lastState,t),this.sendStatePatch(t))}sendStructurePatch(t,e=this.loadedKey){return e?this.sendTrackedPatch(yn(this.lastState,t,e)):(console.warn("[BiomolecularViewer] No structure shown; edit not saved"),Promise.resolve())}sendSwitchPatch(t){return this.sendTrackedPatch(vn(this.lastState,t))}async init(t){this.container=t,this.container.style.position="relative",this.container.style.width="100%",this.container.style.height="100%",this.container.style.display="flex",this.container.style.flexDirection="column",this.container.style.overflow="hidden";try{if(await Je("pdbe-molstar-js",()=>!!window.PDBeMolstarPlugin),!window.PDBeMolstarPlugin)throw new Error("PDBeMolstarPlugin not found on window object.");this.container.textContent="",ue(eo(),this.container),this.viewerTarget=this.container.querySelector("#bm-viewer-target"),this.panelEl=this.container.querySelector(".biomolecular-viewer-root"),this.viewer=new window.PDBeMolstarPlugin,this.panelEl&&await this.initControlPanel(this.panelEl),this.ensureSidePanel(),this.moduleHost.mount($n),document.addEventListener("keydown",this.onDocumentKeyDown),this.plddt.ensureControls(),this.ensureSequenceHeader()}catch(e){console.error("[BiomolecularViewer] init - caught error",e);let n=e instanceof Error?e.message:String(e);throw t.dispatchEvent(new K("Viewer Initialisation Failed",n)),e}}themeChanged(){this.paintRendererBackground()}emitSelection(){if(!this.moduleHost.hasModules||this.reconcilePhase!=="settled"||this.renderedStructureKey==="")return;let t=this.selectedResidueRanges().map(e=>({structure:this.renderedStructureKey,chain:H(e),start:e.start,end:e.end}));this.moduleHost.broadcast(In,t)}reportModuleError(t,e,n){let o=n instanceof Error?n.message:String(n),r=e==="create"?`The ${t} module couldn't start. It will try again on the next update; reloading the viewer also works.`:`The ${t} module hit an error.`,s=new K(r,o);this.reconcilePhase==="unsettled"?this.earlyModuleError=s:this.container?.dispatchEvent(s),this.context?.notify(`BiomolecularStructureViewer: module ${t} failed in ${e}: `+o)}plddtOf(t){if(!t||t!==this.renderedStructureKey)return Pt;let e=this.viewer?.plugin?.managers?.structure?.hierarchy?.current?.structures,n=this.plddtCache;if(n&&n.structures===e)return n.plddt;let o=e?.[0]?.cell?.obj?.data?.models?.[0],r=Pt;if(o)try{let s=tt(o);s.length>0&&Xt(o,s.length)&&(r=Object.freeze(s))}catch{r=Pt}return this.plddtCache={structures:e,plddt:r},r}rendererBackground(){let t=this.viewerTarget??this.container?.querySelector("#bm-viewer-target");return t?We(t).background:re()}paintRendererBackground(){if(!this.viewer)return;let t=this.rendererBackground();try{typeof this.viewer.canvas?.setBgColor=="function"&&this.viewer.canvas.setBgColor(t),this.viewer.plugin?.canvas3d?.setProps&&this.viewer.plugin.canvas3d.setProps({renderer:{backgroundColor:je(t)}})}catch(e){console.debug("[BiomolecularViewer] Could not dynamic-sync Mol* canvas bg:",e)}}lastFilesJson="";syncWorkspaceSelection(t){let e=this.currentWorkspacePath;if(!e){t.value="";return}let n=Array.from(t.options,s=>s.value),o=Hi(n,e);if(o>=0){t.selectedIndex=o;return}let r=document.createElement("option");r.value=e,r.textContent=to(e),t.appendChild(r),t.selectedIndex=t.options.length-1}async loadWorkspaceFiles(t,e,n=!1){let o=this.getConvId()||"";!n&&e&&(this.clearError(!0),e(Fi,{busy:!0}));try{let r=await fetch(`./biomolecular/list-workspace-pdbs?conversationId=${encodeURIComponent(o)}`);if(!r.ok)throw new Error("Failed to retrieve file list.");let a=(await r.json()).files||[],l=JSON.stringify({convId:o,files:a});if(l===this.lastFilesJson&&t&&t.children.length>1){this.syncWorkspaceSelection(t),!n&&e&&e(`Found ${a.length} structure files.`);return}if(this.lastFilesJson=l,t){t.textContent="";let c=document.createElement("option");c.value="",c.textContent=a.length===0?Bi:Ui,c.disabled=!0,c.hidden=a.length>0,t.appendChild(c);for(let d of a){let u=document.createElement("option");u.value=d,u.textContent=to(d),t.appendChild(u)}this.syncWorkspaceSelection(t)}!n&&e&&e(`Found ${a.length} structure files.`)}catch(r){!n&&e&&(e(""),this.showError(`Error scanning files: ${r instanceof Error?r.message:String(r)}`,!0))}}async handleLocalFileUpload(t,e){this.clearError(!0),e(`Uploading & saving ${t.name}\u2026`,{busy:!0});let n=r=>{e(""),this.showError(`Upload failed: ${r}`,!0)},o=new FileReader;o.onload=async r=>{let s=r.target?.result;if(!s)return;let a;try{a=await(await ie("./biomolecular/upload-file",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({filename:t.name,content:s,conversationId:this.getConvId()})})).json()}catch(l){n(l instanceof Error?l.message:String(l));return}if(a.status!=="success"){n(a.error??"unknown error");return}e(`Saved ${t.name}`),await this.openWorkspaceFile(a.path||`.user_uploaded/${a.filename}`,e,Date.now())},o.onerror=()=>{n(`could not read ${t.name}`)},o.readAsText(t)}async openWorkspaceFile(t,e,n){this.clearError(!0);try{await this.sendSwitchPatch({...ji(t),...n===void 0?{}:{revision:n}})}catch(o){e(""),this.showError(`Could not open ${t}: ${o instanceof Error?o.message:String(o)}`,!0)}}async initControlPanel(t){let e=u=>t.querySelector(u),n=t.querySelector("#bm-workspace-select"),o=e("#bm-refresh-files-btn"),r=e("#bm-local-file-input"),s=e("#bm-local-file-btn"),a=t.querySelector("#bm-status-bar"),l=(u,p)=>{a?.show(u,p)};this.errorAlert()?.addEventListener(pe,()=>this.clearError()),o&&(o.onclick=()=>this.loadWorkspaceFiles(n,l)),s&&r&&(s.onclick=()=>r.click(),r.onchange=async()=>{let u=r.files?.[0];u&&await this.handleLocalFileUpload(u,l)}),n&&(n.onfocus=()=>this.loadWorkspaceFiles(n,l,!0),n.onchange=async()=>{let u=n.value;u&&await this.openWorkspaceFile(u,l)}),this.panelStatus=l;let c=this.sidePanel();c&&(c.representation=this.currentPreset||"cartoon"),this.updateComponentChips();let d=async()=>{this.renderedNotesKey=this.notesRenderKey(),this.mountViewportCustomControls(),this.updateAnnotationsVisibilityButton(),this.updateSidePanelNotes(),await this.update3DMarkers()};this.renderUserNotes=d,this.loadWorkspaceFiles(n)}isMounted=!1;cleanupAll(){this.pinAnimFrame&&(cancelAnimationFrame(this.pinAnimFrame),this.pinAnimFrame=null),this.pinOverlay&&(this.pinOverlay.textContent="");try{this.viewer?.visual&&(typeof this.viewer.visual.clearSelection=="function"&&this.viewer.visual.clearSelection(),typeof this.viewer.visual.clearHighlight=="function"&&this.viewer.visual.clearHighlight())}catch{}}async reapplyVisualOverlays(){this.plddt.hasConfidence()&&await this.plddt.applyColoring(),this.plddt.updateLegend(),this.lastPaintedRibbons=[],await this.applyHighlights(!0),this.syncObservedToScene(),this.annotationsVisible&&await this.update3DMarkers()}async setStyle(t,e){return this.withEventSuppression(()=>this.setStyleInternal(t,e))}async setStyleInternal(t,e){if(!t)return!1;this.currentPreset=t;let n=this.sidePanel();if(n&&(n.representation=t),!this.viewer)return!1;let o=t.charAt(0).toUpperCase()+t.slice(1);e&&e(`Switching view to ${o}\u2026`,{busy:!0});try{let r=this.viewer.plugin;await this.waitForStructureReady();let s=r?.managers?.structure?.hierarchy?.current?.structures;if(s&&s.length>0){let a=this.plddt.shouldColorByConfidence();this.plddt.setGlobalTheme(a);let l={type:Ii(t),color:a?Pe:"default"},c=r.state.data.build();for(let d of s){let u=(d.components||[]).filter(jt);if((d.components||[]).length===0)try{let p=await r.builders.structure.tryCreateComponentStatic(d.cell,"polymer");p&&(u=[p])}catch{}for(let p of u){if(!p?.cell)continue;let[h,...g]=p.representations||[];if(!h?.cell){r.builders.structure.representation.buildRepresentation(c,p.cell,l);continue}let b=this.representationParams(r,p,l);b?c.to(h.cell).update(b):(g.push(h),r.builders.structure.representation.buildRepresentation(c,p.cell,l));for(let f of g)c.delete(f.cell.transform.ref)}}return await c.commit(),this.plddt.updateLegend(),e&&e(`View switched to ${o}.`),!0}}catch(r){console.warn("[BiomolecularViewer] setStyle failed:",r)}return e?.(""),!1}representationParams(t,e,n){let o=t.state.data.build(),r=t.builders.structure.representation.buildRepresentation(o,e.cell,n)?.ref;return r?o.getTree().transforms.get(r)?.params:void 0}async waitForStructureReady(t=15e3){let e=this.viewer?.plugin;if(!e)return!1;let n=Date.now(),o=null;for(;Date.now()-n<t;){let r=e.managers?.structure?.hierarchy?.current?.structures,s=e.state?.data?.inTransaction||e.state?.data?.behaviors?.isUpdating?.value;if(r&&r.length>0){if(o=null,(r[0].components||[]).length>0&&!s)return!0}else if(s)o=null;else if(o??=Date.now(),Date.now()-o>=$i)return!1;await new Promise(a=>setTimeout(a,50))}return(e.managers?.structure?.hierarchy?.current?.structures?.length||0)>0}errorAlert(){return this.container?.querySelector("agys-alert")??null}showError(t,e=!1){let n=this.errorAlert();n&&(n.message=t,n.dismissible=e)}clearError(t=!1){let e=this.errorAlert();!e||t&&!e.dismissible||(e.message="",e.dismissible=!1)}async loadStructureAndShow(t,e,n,o){if(!this.viewerTarget)throw new Error("The structure viewer is not mounted.");this.clearError();try{this.cleanupAll(),this.plddt.invalidate(),this.sceneSelections=[],this.sceneHighlights=[],this.observedHighlights=[],this.userNotes=[],this.forgetRangeAnchor(),typeof this.renderUserNotes=="function"&&this.renderUserNotes(),this.currentId=e,this.currentSource=n;let r=this.panelEl?this.panelEl.querySelector("#bm-workspace-select"):null;r&&(n==="workspace"||n==="artifact"?this.syncWorkspaceSelection(r):r.value=""),this.currentStructureUrl=t,this.currentFormat=o;let s=o==="mmcif"?"cif":o,a={customData:{url:t,format:s,ext:s,binary:!1},bgColor:this.rendererBackground(),selectColor:no,hideControls:!1,hideCanvasControls:["reset","expand","animation","controlToggle","controlSwitch","controlInfo","structureTools","screenshot","snapshotControls","snapshotDescription","trajectory","selection"],sequencePanel:this.sequencePanelVisible,leftPanel:!1,rightPanel:!1,logPanel:!1,landscape:!0,validationAnnotation:!1,domainAnnotation:!1,symmetryAnnotation:!1,alphafoldView:!1,defaultPreset:"default"};if(this.viewer?.initParams&&(this.viewer.initParams.hideCanvasControls=["reset","expand","animation","controlToggle","controlSwitch","controlInfo","structureTools","screenshot","snapshotControls","snapshotDescription","trajectory","selection"],this.viewer.initParams.selectColor=no,this.viewer.initParams.defaultPreset="default",this.viewer.initParams.alphafoldView=!1,this.viewer.initParams.sequencePanel=this.sequencePanelVisible,this.viewer.initParams.leftPanel=!1,this.viewer.initParams.rightPanel=!1,this.viewer.initParams.logPanel=!1,this.viewer.initParams.landscape=!0),!this.isMounted||!this.viewer){if(!this.viewer&&(window.PDBeMolstarPlugin&&(this.viewer=new window.PDBeMolstarPlugin),!this.viewer))throw new Error("PDBeMolstarPlugin is not available on window.");await this.viewer.render(this.viewerTarget,{...a,customData:void 0,alphafoldView:!0}),this.isMounted=!0}this.plddt.setGlobalTheme(!1);try{await this.viewer.visual.update(a,!0)}catch(d){console.warn("[BiomolecularViewer] visual.update failed, falling back to render:",d),await this.viewer.render(this.viewerTarget,{...a,customData:void 0,alphafoldView:!0}),this.plddt.setGlobalTheme(!1),this.isMounted=!0}if(this.configurePluginControls(),this.syncSequencePanelState(),!await this.waitForStructureReady())throw new Error("the viewer loaded, but couldn't read a structure from this file: it may be missing, truncated, or not a macromolecular PDB or mmCIF file");this.updateComponentAvailability();let l=this.plddt.resolveForLoadedStructure();this.currentPreset&&this.currentPreset!=="cartoon"?await this.setStyle(this.currentPreset):l?await this.plddt.applyConfidenceColor():await this.plddt.applyDefaultColor(),this.plddt.updateLegend(),this.currentAnnotations=null;let c=this.sidePanel();return c&&(c.domains=[]),await this.loadAnnotations(t,e),this.hookInteractivity(),await this.syncComponentVisibilityWithHierarchy(),await this.resetCamera(),this.currentId=e,this.currentSource=n,this.panelStatus?.(`Loaded: ${e}`),{status:"rendered"}}catch(r){console.error(`[BiomolecularViewer] Failed to load ${e}:`,r);let s=`Failed to load ${e}: ${r instanceof Error?r.message:String(r)}`;return this.errorAlert()?this.showError(s):this.container&&ue(T`<agys-alert .message=${s}></agys-alert>`,this.container),{status:"failed",message:s}}}async resetCamera(){try{await this.viewer?.visual?.reset?.({camera:!0})}catch(t){console.warn("[BiomolecularViewer] Error resetting the camera:",t)}}getConvId(){if(this.context&&typeof this.context.getConversationId=="function"){let e=this.context.getConversationId();if(e&&e!=="null"&&e!=="undefined"&&e!=="")return e}let t=new URLSearchParams(window.location.search);return t.get("conversationId")||t.get("convId")||""}configurePluginControls(){let t=this.viewer?.plugin;if(!(!t||!t.config))try{let e=t.config;if(typeof e.set!="function")return;for(let[n]of e.entries?.()||[])String(n&&(n.key||n.name)||n).startsWith("viewport.")&&e.set(n,!1)}catch(e){console.warn("[BiomolecularViewer] Failed to configure plugin viewport controls:",e)}}selectionsPatchFor(t,e){let n=wn(t,e,this.idFloor,this.residueNameLookup);return this.idFloor=Math.max(this.idFloor,n.nextSelectionId??1),n}async syncUserNotes(t=[]){let e=[];for(let r of this.userNotes){(typeof r.id!="string"||!r.id)&&(r.id=Ne([...this.sceneSelections,...this.userNotes],this.idFloor));let s=En(r,r.id);s&&e.push(s)}let n=[...t,...this.sceneSelections];this.sceneSelections=dt(this.sceneSelections,"labelled",e);let o={...this.selectionsPatchFor(this.sceneSelections,n),annotations:this.annotationsVisible};await this.sendStructurePatch(o)}notesRenderKey(){return JSON.stringify([this.annotationsVisible,this.userNotes])}residueNameCache=null;residueNameLookup=(t,e)=>this.residueNameAt(t,e);residueNameAt(t,e){let o=this.viewer?.plugin?.managers?.structure?.hierarchy?.current?.structures?.map(r=>r.cell?.obj?.data).filter(Boolean)||[];if(o.length!==0)return(!this.residueNameCache||this.residueNameCache.source!==o[0])&&(this.residueNameCache={source:o[0],names:An(o)}),this.residueNameCache.names.get(vt(t,e))}residueRangeLabel(t){let e=(t.chain||"A").toUpperCase(),n=o=>{let r=this.residueNameAt(e,o);return r?`${r} ${o}`:`${o}`};return t.start===t.end?`${e} | ${n(t.start)}`:`${e} | ${n(t.start)}\u2013${n(t.end)}`}saveComponentPreferences(t=this.loadedKey){this.sendStructurePatch({components:{...this.components}},t)}updateComponentChips(){let t=this.sidePanel();t&&(t.components={...this.components})}updateComponentAvailability(){let t=this.viewer?this.viewer.plugin:null;if(!t)return;let e=this.sidePanel();e&&(e.availableComponents=Yt(t))}async toggleComponent(t,e){let n=this.viewer?this.viewer.plugin:null;n&&await this.withEventSuppression(()=>Gt(n,t,e))}async syncComponentVisibilityWithHierarchy(){if(this.viewer?.plugin){for(let t of ce)await this.toggleComponent(t.kind,this.components[t.key]);await this.plddt.applyColoring()}}hookInteractivity(){let t=this.viewer?this.viewer.plugin:null;if(t){for(let e of this.pluginSubs)try{e.unsubscribe()}catch{}this.pluginSubs=[],this.ensurePinOverlay();try{if(t.managers?.structure?.selection?.events?.changed){let e=t.managers.structure.selection.events.changed.subscribe(()=>{this.updateSelection()});e&&typeof e.unsubscribe=="function"&&this.pluginSubs.push(e)}if(t.behaviors&&t.behaviors.interaction){let e=t.behaviors.interaction.click.subscribe(n=>{if(!n||!n.current)return;this.selectFromClick(n);let o=n.current.loci;if(!o||o.kind==="empty-loci"){this.panelStatus?.("Selection cleared");return}let s=Tn(o);if(!s||s.auth_seq_id===void 0)return;let a=s.auth_comp_id?`${s.auth_comp_id} ${s.auth_seq_id}`:`${s.auth_seq_id}`,l=s.auth_asym_id?`${s.auth_asym_id} | ${a}`:a;this.panelStatus?.(`Selected: ${l}`)});e&&typeof e.unsubscribe=="function"&&this.pluginSubs.push(e),this.disableModifierClickFocus(),this.watchUserHighlights(),this.watchPickingGranularity(),this.updateSelection()}this.watchCameraClipping()}catch(e){console.warn("[BiomolecularViewer] Interactivity hook error:",e)}}}watchCameraClipping(){let t=this.viewer?.plugin?.canvas3d?.didDraw;if(!t||typeof t.subscribe!="function")return;let e=t.subscribe(()=>{this.restoreClippedStructure()});e&&typeof e.unsubscribe=="function"&&this.pluginSubs.push(e)}restoreClippedStructure(){let t=this.viewer?.plugin?.canvas3d,e=t?.camera;if(!e?.state||e.transition?.inTransition)return;let n=t.boundingSphereVisible;if(!n||typeof e.getTargetDistance!="function")return;let o=qt(e.state,n,e.getTargetDistance(n.radius));o!==null&&e.setState({radius:o,radiusMax:Math.max(e.state.radiusMax??0,o)},0)}ensurePinOverlay(){if(!this.viewerTarget)return;let t=this.viewerTarget.querySelector(".msp-viewport")||this.viewerTarget,e=t.querySelector("#bm-pin-overlay");e||(e=document.createElement("div"),e.id="bm-pin-overlay",e.className="bm-pin-overlay",t.appendChild(e)),this.pinOverlay=e}mountViewportCustomControls(){let t=this.container?.querySelector(".biomolecular-viewer-root")||this.viewerTarget;if(!t)return;let e=t.querySelector("#bm-viewport-custom-controls")||this.customControlsEl;if(!e)return;this.customControlsEl=e;let n=this.viewerTarget?.querySelector(".msp-viewport-controls"),o=n??this.viewerTarget;o&&e.parentElement!==o&&o.appendChild(e);let r=e.querySelector("#bm-camera-controls");r&&(r.hidden=!n)}rootEl(){return this.container?.querySelector(".biomolecular-viewer-root")||this.viewerTarget}sidePanel(){let t=this.rootEl()?.querySelector("bm-side-panel")??null;return t&&!this.wiredPanels.has(t)&&(this.wiredPanels.add(t),this.wireSidePanel(t)),t}wireSidePanel(t){let e=(n,o)=>{t.addEventListener(n,r=>{o(r.detail)})};e("rep-change",({rep:n})=>{let o=this.loadedKey;this.setStyle(n,this.panelStatus).then(()=>{this.sendStructurePatch({style:n},o)})}),e("component-toggle",({key:n})=>{this.toggleComponentChip(n)}),e("confidence-toggle",()=>{this.plddt.toggleLegend()}),e("granularity-change",({granularity:n})=>{this.setPickingGranularity(n)}),e("selection-remove",({item:n})=>{this.removeSelectionItem(n),this.emitSelection()}),e("selection-clear",()=>{this.clearMolstarSelection(),this.emitSelection()}),e("selection-save",({hex:n,text:o})=>{this.saveSelection(n,o)}),e("annotations-toggle",()=>{this.toggleAnnotationsVisible()}),e("delete-all-annotations",()=>{this.deleteSelections(this.sceneSelections)}),e("annotation-rename",({index:n,text:o})=>{this.renameSelection(n,o)}),e("annotation-delete",({index:n})=>{let o=this.sceneSelections[n];o&&this.deleteSelections([o])}),e("annotation-zoom",({index:n,residue:o})=>{let r=this.sceneSelections[n],s=r&&this.notePart(r,o);s&&bt(this.viewer,s,this.panelStatus)}),e("annotation-hover",({index:n,residue:o})=>{let r=this.sceneSelections[n];this.clearHoverHighlight();let s=r&&this.notePart(r,o);s&&this.hoverHighlight(s)}),e("annotation-hover-end",()=>{this.clearHoverHighlight()}),e("panel-resize",()=>{this.requestViewerResize()})}notePart(t,e){if(t.residues.length===0)return null;let n=ut(t);if(e===null)return n;let o=fe(t)[e];return o?o.ranges.length>0?{...n,ranges:o.ranges}:null:n}hoverHighlight(t){let e=gt(t,ye(t),!1);if(e.length===0)return;let n=this.viewer,o=n?.plugin?.managers?.interactivity?.lociHighlights;try{if(typeof n?.getLociForParams=="function"&&typeof o?.highlightOnly=="function"){let r=n.getLociForParams(e);r&&r.kind!=="empty-loci"&&o.highlightOnly({loci:r},!1);return}n?.visual?.highlight?.({data:e})}catch(r){console.warn("[BiomolecularViewer] Could not highlight:",r)}}clearHoverHighlight(){let t=this.viewer?.visual;typeof t?.clearHighlight=="function"&&t.clearHighlight()}async deleteSelections(t){let e=new Set(t.map(r=>r.id));if(e.size===0)return;let n=this.sceneSelections.filter(r=>!e.has(r.id)),o=t.some(z);o&&(this.userNotes=qe(n)),await this.commitSelectionEdit(n,o)}updateSidePanelNotes(){let t=this.sidePanel();t&&(t.notes=this.sceneSelections.map(e=>({id:e.id,text:z(e)?e.label??"":"",color:Le(e),residues:this.chipLabels(e)})))}async toggleComponentChip(t){let e=ce.find(r=>r.key===t);if(!e)return;let n=this.loadedKey;this.components[t]=!this.components[t],this.updateComponentChips();let o=this.components[t];this.panelStatus?.(`${o?"Showing":"Hiding"} ${e.label}\u2026`,{busy:!0});try{await this.toggleComponent(e.kind,o),await this.reapplyVisualOverlays()}catch(r){throw this.panelStatus?.(""),r}this.panelStatus?.(`${e.label} ${o?"shown":"hidden"}.`),this.saveComponentPreferences(n)}ensureSidePanel(){let t=this.rootEl();if(!t)return;this.mountViewportCustomControls();let e=t.querySelector("#bm-toggle-panel-btn");e&&!e.hasClickListener&&(e.hasClickListener=!0,e.addEventListener("click",n=>{n.stopPropagation(),this.setSidePanelOpen(!this.sidePanelOpen)})),this.ensureCameraControls(),this.updateSidePanel(),this.updateAnnotationsVisibilityButton()}ensureCameraControls(){let t=this.rootEl();if(!t)return;let e=r=>{try{this.viewer?.plugin?.managers?.camera?.[r]?.()}catch(s){console.warn(`[BiomolecularViewer] Camera ${r} failed:`,s)}},n=[["#bm-reset-zoom-btn",()=>{this.resetCamera()}],["#bm-menu-reset-zoom-btn",()=>{this.resetCamera()}],["#bm-orient-axes-btn",()=>e("orientAxes")],["#bm-reset-axes-btn",()=>e("resetAxes")]];for(let[r,s]of n){let a=t.querySelector(r);!a||this.wiredCameraElements.has(a)||(this.wiredCameraElements.add(a),a.addEventListener("click",l=>{l.stopPropagation(),s()}))}let o=t.querySelector("#bm-camera-controls");o&&!this.wiredCameraElements.has(o)&&(this.wiredCameraElements.add(o),this.wireCameraMenu(o))}wireCameraMenu(t){let e=t.querySelector(".bm-camera-menu"),n=t.querySelector("#bm-reset-zoom-btn"),o=r=>{if(r.key!=="Escape"||t.classList.contains("dismissed")||!t.matches(":hover")&&!t.classList.contains("keyboard-focus"))return;let s=t.classList.contains("keyboard-focus");t.classList.add("dismissed"),e?.matches(":focus-within")&&(n?.focus(),s||t.classList.remove("keyboard-focus")),r.stopPropagation()};t.addEventListener("focusin",r=>{let s=r.composedPath()[0],a=s instanceof Element&&s.matches(":focus-visible");t.classList.toggle("keyboard-focus",a)}),t.addEventListener("pointerdown",()=>{t.classList.remove("keyboard-focus")}),t.addEventListener("keydown",o),t.addEventListener("pointerenter",()=>{document.addEventListener("keydown",o,{capture:!0})}),t.addEventListener("pointerleave",()=>{document.removeEventListener("keydown",o,{capture:!0}),t.classList.contains("keyboard-focus")||t.classList.remove("dismissed")}),t.addEventListener("focusout",r=>{let s=r.relatedTarget;(!s||!t.contains(s))&&(t.classList.remove("keyboard-focus"),t.matches(":hover")||t.classList.remove("dismissed"))})}setSidePanelOpen(t){this.sidePanelOpen=t,Ki(t),this.updateSidePanel(),this.requestViewerResize()}requestViewerResize(){requestAnimationFrame(()=>{try{this.viewer?.plugin?.canvas3d?.handleResize?.()}catch(t){console.debug("[BiomolecularViewer] canvas resize failed:",t)}window.dispatchEvent(new Event("resize"))})}updateSidePanel(){let t=this.rootEl();if(!t)return;let e=this.sidePanel();e&&(e.hidden=!this.sidePanelOpen);let n=t.querySelector("#bm-toggle-panel-btn");if(!n)return;let o=this.sidePanelOpen?"Hide the controls panel":"Show the controls panel";n.label=o,n.tooltip=o,n.expanded=this.sidePanelOpen,n.controls=e?[e]:[],n.leadingIcon=this.sidePanelOpen?"right_panel_close":"right_panel_open"}toggleAnnotationsVisible(){this.annotationsVisible=!this.annotationsVisible,this.updateAnnotationsVisibilityButton(),this.flashAnnotationModeStatus(),typeof this.renderUserNotes=="function"?this.renderUserNotes():this.update3DMarkers(),this.sendStructurePatch({annotations:this.annotationsVisible})}flashAnnotationModeStatus(){this.panelStatus?.(this.annotationsVisible?"Annotations shown.":"Annotations hidden.")}updateAnnotationsVisibilityButton(){let t=this.sidePanel();t&&(t.annotationsVisible=this.annotationsVisible)}ensureSequenceHeader(){let t=this.container?.querySelector(".biomolecular-viewer-root")||this.viewerTarget;if(!t)return null;let e=t.querySelector("#bm-sequence-header");if(e&&!e.hasClickListener&&(e.hasClickListener=!0,e.addEventListener("click",n=>{n.stopPropagation(),this.setSequencePanelVisible(!0)})),!this.sequenceRowObserver&&this.viewerTarget&&typeof MutationObserver<"u"){let n=!1;this.sequenceRowObserver=new MutationObserver(()=>{n||(n=!0,requestAnimationFrame(()=>{n=!1,this.injectSequenceHideButton()}))}),this.sequenceRowObserver.observe(this.viewerTarget,{childList:!0,subtree:!0})}return this.injectSequenceHideButton(),this.updateSequenceHeader(),e}setSequencePanelVisible(t){this.sequencePanelVisible=t,this.syncSequencePanelState()}injectSequenceHideButton(){let t=this.viewerTarget?.querySelector(".msp-sequence-select");if(!t)return;let e=Array.from(t.children).find(l=>l instanceof HTMLElement&&l.tagName==="SPAN"&&/^Sequence( of)?$/.test(l.textContent?.trim()??"")),n=`Hide sequence${e?.textContent?.trim().endsWith(" of")?" of":""}`,o=t.querySelector(".bm-sequence-hide-btn");if(o){let l=o.querySelector(".bm-sequence-hide-text");l&&l.textContent!==n&&(l.textContent=n),e&&e.style.display!=="none"&&(e.style.display="none");return}let r=document.createElement("button");r.type="button",r.className="bm-sequence-hide-btn",r.title="Hide the sequence panel",r.setAttribute("aria-expanded","true");let s=document.createElement("agys-icon");s.name="expand_less";let a=document.createElement("span");a.className="bm-sequence-hide-text",a.textContent=n,r.append(s,a),r.addEventListener("click",l=>{l.stopPropagation(),this.setSequencePanelVisible(!1)}),e?(e.style.display="none",t.insertBefore(r,e)):t.prepend(r)}updateSequenceHeader(){let t=this.container?.querySelector(".biomolecular-viewer-root")||this.viewerTarget;if(!t)return;let e=t.querySelector("#bm-sequence-header");e&&(e.hidden=this.sequencePanelVisible,e.setAttribute("aria-expanded",String(this.sequencePanelVisible)))}syncSequencePanelState(){this.rootEl()?.toggleAttribute("data-sequence-hidden",!this.sequencePanelVisible);try{this.paintRendererBackground();let t=this.viewer?.plugin;if(t?.layout){let e=t.layout.state,n=this.sequencePanelVisible?"full":"hidden";t.layout.setProps({regionState:{...e?.regionState,left:"hidden",right:"hidden",bottom:"hidden",top:n}}),requestAnimationFrame(()=>{t.canvas3d?.handleResize?.()})}}catch(t){console.debug("[BiomolecularViewer] Error syncing sequence state:",t)}this.updateSequenceHeader()}async loadAnnotations(t,e){let n="";t.includes("path=")&&(n=new URLSearchParams(t.split("?")[1]).get("path")||"");let o=e||this.currentId||"",r=this.getConvId();try{let s=`./biomolecular/get-annotations?conversationId=${encodeURIComponent(r)}&path=${encodeURIComponent(n)}&id=${encodeURIComponent(o)}`,a=await fetch(s);if(a.ok){let l=await a.json();if(l&&l.domains&&l.domains.length>0){this.currentAnnotations=l;let c=this.sidePanel();c&&(c.domains=l.domains.map(d=>({start:d.start,end:d.end,length:d.length})))}}}catch(s){console.warn("[BiomolecularViewer] Annotations fetch error:",s)}}async update3DMarkers(){if(!this.viewer)return;if(!this.annotationsVisible){this.pinOverlay&&this.pinOverlay.querySelectorAll(".bm-pin").forEach(n=>n.remove()),await this.applyAnnotationHighlights();return}let t=()=>{let n=this.viewer?.plugin,r=n?.managers?.structure?.hierarchy?.current?.structures?.[0];return!n||!n.canvas3d||!r||!r.components?!1:r.components.some(s=>s.representations&&s.representations.length>0)},e=0;for(;!t()&&e<30;){if(!this.annotationsVisible){await this.applyAnnotationHighlights();return}await new Promise(n=>setTimeout(n,200)),e++}if(!t()){console.warn("[BiomolecularViewer] Viewer failed to become ready for markers.");return}if(!this.annotationsVisible){await this.applyAnnotationHighlights();return}await this.applyAnnotationHighlights(),this.updatePinOverlays()}async applyOverpaints(t){let e=this.viewer?.visual;t.length===0||!e||typeof e.select!="function"||await this.withEventSuppression(async()=>{try{await e.select({data:t,keepColors:!0,keepRepresentations:!0})}catch(n){console.warn("[BiomolecularViewer] Failed to apply overpaints:",n)}})}async clearVisualHighlights(){let t=this.viewer?.visual;t&&typeof t.clearSelection=="function"&&await this.withEventSuppression(async()=>{try{await t.clearSelection(void 0,{keepColors:!1,keepRepresentations:!0})}catch(e){console.warn("[BiomolecularViewer] clearSelection failed:",e)}}),this.lastPaintedRibbons=[]}syncObservedToScene(){this.observedHighlights=me(this.sceneHighlights)}async applyHighlights(t=!1){t||await this.clearVisualHighlights(),await this.paintSelections(!0)}get isEventSuppressed(){return this.eventSuppressionDepth>0}async withEventSuppression(t){this.eventSuppressionDepth++;try{return await t()}finally{this.eventSuppressionDepth--}}watchUserHighlights(){let t=this.viewer?.plugin;if(!t?.state?.data?.events?.cell?.stateUpdated)return;let e=t.state.data.events.cell.stateUpdated.subscribe(n=>{if(this.isEventSuppressed)return;let o=n?.cell?.transform?.tags;(n?.cell?.transform?.transformer?.id?.includes("overpaint")||Array.isArray(o)&&o.includes("overpaint-controls"))&&(this.userHighlightDebounceTimer&&clearTimeout(this.userHighlightDebounceTimer),this.userHighlightDebounceTimer=setTimeout(()=>{if(!this.isEventSuppressed)try{let s=this.extractOverpaints();if(s!==null&&JSON.stringify(s)!==JSON.stringify(this.observedHighlights)&&JSON.stringify(s)!==JSON.stringify(Ut(this.sceneHighlights))){let a=Sn(this.sceneSelections,this.sceneHighlights,s);this.observedHighlights=a.highlights,this.sceneHighlights=a.highlights;let l=this.sceneSelections;if(this.sceneSelections=dt(a.selections,"color",xn(a.highlights,a.selections,this.idFloor),this.idFloor),a.recolored.size>0){for(let c of this.userNotes){let d=typeof c.id=="string"?a.recolored.get(c.id):void 0;d&&(c.color=d)}this.syncUserNotes(l).then(()=>this.renderUserNotes?.()).catch(c=>{console.warn("[biomolecular] failed to recolor notes",c)})}else this.sendStructurePatch(this.selectionsPatchFor(this.sceneSelections,l))}}catch(s){console.warn("[biomolecular] failed to read user highlights",s)}},300))});e&&typeof e.unsubscribe=="function"&&this.pluginSubs.push(e)}watchPickingGranularity(){let t=this.viewer?.plugin?.managers?.interactivity?.events?.propsUpdated;if(!t||typeof t.subscribe!="function")return;let e=t.subscribe(()=>{this.updateSelection()});e&&typeof e.unsubscribe=="function"&&this.pluginSubs.push(e)}selectFromClick(t){let e=this.viewer?.plugin;if(!e||e.selectionMode||t.button!==void 0&&t.button!==1)return;let n=t.modifiers??{};if(n.alt)return;let o=e.managers?.interactivity?.lociSelects;if(!o)return;let r=t.current?.loci,s=!r||r.kind==="empty-loci",a=n.control||n.meta;if(a&&s)return;let l=e.managers?.structure?.focus;try{if(s){o.deselectAll(),this.forgetRangeAnchor(),this.emitSelection();return}let c=o.normalizedLoci?.({loci:r},!0)?.loci??r;if(a)o.toggle({loci:r}),l&&(l.referenceLoci=c),this.focusSelection(c,!0);else if(n.shift){let d=l?.tryGetRange?.(c);o.select({loci:d??r}),this.focusSelection(d??c)}else o.selectOnly({loci:r}),l&&(l.referenceLoci=c);this.emitSelection()}catch(c){console.warn("[BiomolecularViewer] Could not select:",c)}}focusSelection(t,e=!1){let n=this.viewer?.plugin,o=n?.managers?.structure?.focus;if(typeof o?.setFromLoci!="function")return;let r=t?.structure,s=n.managers.structure.selection?.getLoci?.(r),a=o.referenceLoci;if(e&&s&&!s.elements?.length){o.clear?.(),o.referenceLoci=a;return}let l=s?.elements?.length?s:t;o.setFromLoci(l),o.referenceLoci=a,n.managers?.camera?.focusLoci?.(l)}disableModifierClickFocus(){let t=e=>e.filter(n=>!n?.modifiers?.control&&!n?.modifiers?.meta);this.editClickBindings("ms-plugin.representation-focus-loci",{clickFocusExtend:()=>[],clickFocusAdd:()=>[]}),this.editClickBindings("ms-plugin.camera-focus-loci",{clickCenterFocus:t,clickResetCameraOnEmpty:t})}editClickBindings(t,e){let n=this.viewer?.plugin,o=n?.state?.behaviors;try{let r=o?.cells?.get?.(t)?.transform?.params;if(!r?.bindings)return;let s={...r.bindings},a=!1;for(let[c,d]of Object.entries(e)){let u=s[c];if(!Array.isArray(u?.triggers))continue;let p=d(u.triggers);p.length!==u.triggers.length&&(s[c]=p.length===0?{triggers:[],action:"",description:""}:{...u,triggers:p},a=!0)}if(!a)return;let l=o.build().to(t).update({...r,bindings:s});Promise.resolve(n.runTask(o.updateTree(l))).catch(c=>{console.warn(`[BiomolecularViewer] ${t} bindings kept:`,c)})}catch(r){console.warn(`[BiomolecularViewer] ${t} bindings kept:`,r)}}selectedResidueRanges(){return Nn(this.viewer?.plugin)}updateSelection(){this.selectedRanges=this.selectedResidueRanges(),this.scheduleSelectedRangesPost();let t=this.sidePanel();t&&(t.selection={ranges:this.selectedRanges,items:this.selectionItems()},t.granularity=this.pickingGranularity())}scheduleSelectedRangesPost(){this.selectedRangesDebounceTimer&&clearTimeout(this.selectedRangesDebounceTimer),this.selectedRangesDebounceTimer=setTimeout(()=>{this.selectedRangesDebounceTimer=null;let t=ot(this.selectedRanges,this.residueNameLookup),e=JSON.stringify(t);e!==this.postedSelectedRanges&&(this.postedSelectedRanges=e,this.sendStatePatch({activeSelection:t}).catch(n=>{console.warn("[biomolecular] failed to post active selection",n)}))},Di)}selectionItems(){let t=[],e=fe({residues:this.selectedRanges,chains:this.selectedWholeChains()});for(let n of e){if(n.chain){t.push({label:Ae(n),ranges:n.ranges,chain:!0});continue}let o=n.ranges[0];if(o.end-o.start+1>Oi){t.push({label:this.residueRangeLabel(o),ranges:[o]});continue}for(let r=o.start;r<=o.end;r++){let s={...o,start:r,end:r};t.push({label:this.residueRangeLabel(s),ranges:[s]})}}return t}removeSelectionItem(t){let e=this.viewer,n=e?.plugin?.managers?.interactivity?.lociSelects;if(!n||typeof e.getLociForParams!="function")return;let o=t.chain?[{auth_asym_id:H(t.ranges[0]??{})}]:t.ranges.map(r=>({auth_asym_id:H(r),start_auth_residue_number:r.start,end_auth_residue_number:r.end}));try{let r=e.getLociForParams(o);r&&r.kind!=="empty-loci"&&n.deselect({loci:r},!1)}catch(r){console.warn("[BiomolecularViewer] Could not deselect:",r)}this.updateSelection()}resolvePendingChains(t){return un(t,e=>this.chainResidues(e))}chainResidues(t){let e=this.viewer,n=e?.plugin?.managers?.structure?.hierarchy?.current?.structures;if(typeof e?.getLociForParams!="function"||!n?.length)return null;let o=this.chainResidueCache;(!o||o.structures!==n)&&(o={structures:n,byChain:new Map},this.chainResidueCache=o);let{byChain:r}=o,s=r.get(t);if(s)return s;try{let a=Ln(e.getLociForParams([{auth_asym_id:t}]),t);return r.set(t,a),a}catch(a){return console.warn(`[BiomolecularViewer] Could not find chain ${t}:`,a),null}}pickingGranularity(){return this.viewer?.plugin?.managers?.interactivity?.props?.granularity==="chain"?"chain":"residue"}setPickingGranularity(t){try{this.viewer?.plugin?.managers?.interactivity?.setProps?.({granularity:t})}catch(e){console.warn("[BiomolecularViewer] Could not set the granularity:",e)}this.forgetRangeAnchor(),this.updateSelection()}onDocumentKeyDown=t=>{if(t.key!=="Escape"||this.selectedRanges.length===0)return;let e=t.composedPath()[0];e instanceof HTMLElement&&(e.isContentEditable||["INPUT","TEXTAREA","SELECT"].includes(e.tagName))||(this.clearMolstarSelection(),this.emitSelection())};clearMolstarSelection(){try{this.viewer?.plugin?.managers?.interactivity?.lociSelects?.deselectAll(),this.viewer?.plugin?.managers?.structure?.focus?.clear?.()}catch(t){console.warn("[BiomolecularViewer] Could not clear the selection:",t)}this.forgetRangeAnchor(),this.updateSelection()}forgetRangeAnchor(){let t=this.viewer?.plugin?.managers?.structure?.focus;t&&(t.referenceLoci=void 0)}selectedWholeChains(){return cn(this.selectedRanges,t=>this.chainResidues(t))}chipLabels(t){return fe(t).map(e=>Ae(e,n=>this.residueRangeLabel(n)))}async colorSelectedResidues(t){if(!O(t))return;let e=this.selectedRanges;if(e.length===0)return;let n=kn(this.sceneSelections,e,t,this.idFloor,this.selectedWholeChains());await this.commitSelectionEdit(n.selections),this.clearMolstarSelection()}async saveSelection(t,e){let n=this.selectedRanges;if(n.length===0){this.panelStatus?.(qi);return}let o=e.trim();if(!o){await this.colorSelectedResidues(t);return}let r=Rn(this.sceneSelections,n,o,t,this.idFloor,this.selectedWholeChains()).selections;await this.commitNoteEdit(r),this.clearMolstarSelection(),this.panelStatus?.(Vi)}async renameSelection(t,e){let n=e.trim(),o=this.sceneSelections[t];if(!n||!o)return;let r=z(o)?Cn(this.sceneSelections,o.id,o.residues,n,o.color):this.sceneSelections.map(s=>s.id===o.id?{...s,label:n,color:Le(s)}:s);r&&await this.commitNoteEdit(r)}async commitNoteEdit(t){let e=this.loadedKey,n=this.sceneSelections;this.sceneSelections=t,this.sceneHighlights=Oe(t),this.userNotes=qe(t),this.annotationsVisible=!0,this.updateAnnotationsVisibilityButton(),await this.withEventSuppression(async()=>{await this.applyHighlights(),this.syncObservedToScene(),await this.renderUserNotes?.()});let o={...this.selectionsPatchFor(t,n),annotations:!0};await this.sendStructurePatch(o,e).catch(r=>{console.warn("[biomolecular] failed to save the note",r)})}async commitSelectionEdit(t,e=!1){let n=this.loadedKey,o=this.sceneSelections;this.sceneSelections=t,this.sceneHighlights=Oe(t),await this.withEventSuppression(async()=>{await this.applyHighlights(),this.syncObservedToScene(),e&&await this.renderUserNotes?.()});let r=this.selectionsPatchFor(t,o);await this.sendStructurePatch(r,n).catch(s=>{console.warn("[biomolecular] failed to save selections",s)})}extractOverpaints(){let t=this.viewer?.plugin,e=t?.managers?.structure?.hierarchy?.current?.structures;if(!e?.length)return null;let n=[],o=!1;for(let r of e){let s=r.cell?.obj?.data;if(r.components)for(let a of r.components){let l=a.cell?.transform?.tags;if(!(Array.isArray(l)&&l.includes("pdbe-molstar.added-component"))&&a.representations)for(let c of a.representations){let d=c.cell?.transform?.ref;if(!(!d||!t.state?.data?.cells)){o=!0;for(let u of t.state.data.cells.values()){let p=u.transform?.tags;if(u.transform?.parent!==d||!u.transform?.transformer?.id?.includes("overpaint")&&!(Array.isArray(p)&&p.includes("overpaint-controls")))continue;let h=u.params?.values?.layers||u.transform?.params?.layers||[],g=[];for(let b of h){if(!b?.bundle||!b.clear&&b.color===void 0)continue;let f=this.bundleToHighlight(b.bundle,b.color??0,s);f&&(g=b.clear?Ce(g,f.residues):Ee(g,f))}n.push(...g)}}}}}return o?Bt(n,this.lastPaintedRibbons.map(r=>({color:r.color,residues:r.residues})),this.sceneHighlights):null}bundleToHighlight(t,e,n){try{let o=Ft(e),r=[],s=t?.elements||[],a=n?.unitMap,l=(u,p)=>u&&typeof u.value=="function"?u.value(p):u?u[p]:null,c=(u,p)=>{let h=u?.index;if(!h)return null;if(typeof h=="function")return h(p);if(typeof h.get=="function")return h.get(p);let g=h[p];return typeof g=="number"?g:null},d=(u,p)=>{let h=u?.model?.atomicHierarchy;if(!h)return null;let g=u.elements?u.elements[p]??p:p,b=c(h.residueAtomSegments,g);if(b===null)return null;let f=l(h.residues?.auth_seq_id,b),S=c(h.chainAtomSegments,g)??0,R=l(h.chains?.auth_asym_id,S)??"";if(f==null)return null;let C=Number(f);return Number.isFinite(C)?{seqId:C,chain:R}:null};for(let u of s){let p=[];if(a&&u.groupedUnits)for(let f of u.groupedUnits){let S=Array.isArray(f)?f:f&&typeof f.length=="number"?Array.from(f):[f];for(let R of S){let C=a.get?.(R)??a[R];C&&p.push(C)}}if(p.length===0)continue;let h=[],g=u.ranges;if(g){let f=typeof g.length=="number"?g.length:typeof g.size=="number"?g.size:0,S=R=>typeof g.get=="function"?g.get(R):g[R];for(let R=0;R<f-1;R+=2){let C=S(R),M=S(R+1);C!==void 0&&M!==void 0&&h.push([C,M])}}let b=u.set;if(b){let f=typeof b.length=="number"?b.length:typeof b.size=="number"?b.size:0,S=R=>typeof b.get=="function"?b.get(R):b[R];for(let R=0;R<f;R++){let C=S(R);C!==void 0&&h.push([C,C])}}for(let f of p)for(let[S,R]of h){let C=d(f,S),M=d(f,R);C&&M&&r.push({chain:C.chain||void 0,start:C.seqId,end:M.seqId})}}return r.length===0?null:{residues:r,color:o}}catch(o){return console.debug("[BiomolecularViewer] Failed to parse overpaint bundle:",o),null}}async applyAnnotationHighlights(){await this.paintSelections(!1)}hasLiveRepresentations(){let e=this.viewer?.plugin?.managers?.structure?.hierarchy?.current?.structures?.[0],n=e?.components?.some(o=>o.representations&&o.representations.length>0);return!!(e?.cell?.obj&&n)}async paintSelections(t){if(!this.viewer)return;let e=this.lastPaintedRibbons;this.lastPaintedRibbons=[],e.length>0&&await this.clearAnnotationHighlights(e);let n=this.annotationsVisible&&st(this.sceneSelections).length>0&&this.hasLiveRepresentations(),o=n?pt(this.sceneSelections,{labelled:!0}).filter(a=>a.labelled):[],r=t?void 0:[...e,...o].flatMap(a=>a.residues);if(r&&r.length===0)return;let s=pt(this.sceneSelections,{labelled:n,touching:r});this.lastPaintedRibbons=o;try{await this.applyOverpaints(s.flatMap(a=>a.residues.map(l=>({auth_asym_id:(l.chain||"A").toUpperCase(),start_auth_residue_number:l.start,end_auth_residue_number:l.end,color:a.color,focus:!1}))))}catch(a){console.warn("[BiomolecularViewer] Error painting selections:",a)}}async clearAnnotationHighlights(t){if(!this.viewer||t.length===0)return;let e=t.flatMap(n=>n.residues.map(o=>({auth_asym_id:(o.chain||"A").toUpperCase(),start_auth_residue_number:o.start,end_auth_residue_number:o.end})));e.length!==0&&await this.withEventSuppression(async()=>{try{let n=this.viewer.getStructures?.()||[],o=this.viewer?.plugin;if(o&&n.length>0)for(let r of n){let s=r.structureRef;if(!s||!s.components)continue;let a=this.viewer.getSelections?.(e,r.number)||[];if(a.length===0)continue;let l=a.map(u=>({bundle:u.bundle,color:0,clear:!0})),c=o.build(),d=!1;for(let u of s.components){let p=u.cell?.transform?.tags;if(!(Array.isArray(p)&&p.includes("pdbe-molstar.added-component"))&&u.representations)for(let h of u.representations){let g=h.cell?.transform?.ref;if(!g)continue;let b=null;if(o.state?.data?.cells){for(let f of o.state.data.cells.values())if(f.transform?.parent===g&&(f.transform?.transformer?.id?.includes("overpaint")||f.transform?.transformer?.info?.name?.includes("overpaint")||Array.isArray(f.transform?.tags)&&f.transform.tags.includes("overpaint-controls")||f.transform?.tags==="overpaint-controls")){b=f;break}}b&&(c.to(b.transform.ref).update(f=>({layers:(f.layers||[]).concat(l)})),d=!0)}}d&&await c.commit()}}catch(n){console.warn("[BiomolecularViewer] Error clearing annotation highlights by residue IDs:",n)}})}updatePinOverlays(){if(this.ensurePinOverlay(),!this.pinOverlay||(this.pinOverlay.querySelectorAll(".bm-pin").forEach(o=>o.remove()),this.pinAnimFrame&&(cancelAnimationFrame(this.pinAnimFrame),this.pinAnimFrame=null),!this.annotationsVisible||!this.userNotes||this.userNotes.length===0||!this.viewer))return;let t=this.userNotes.map((o,r)=>{let s=Te(o);return s?{note:o,range:s,idx:r}:null}).filter(Boolean);if(t.length===0)return;let e=t.map(o=>{let r=document.createElement("div");r.className="bm-pin";let s=ye(o.note);r.style.setProperty("--bm-note-color",s);let a=this.chipLabels({residues:se(o.note),chains:o.note.chains}).join(", ")||o.note.region||`${o.note.chain_id||o.note.chain||"A"} ${o.note.residue_number||o.range.start}`,l=o.note.note||"";ue(T`
        ${Qn("var(--bm-note-color)",Pn(s,.17))}
        <div class="bm-pin-tooltip">
          <div class="bm-pin-label">${a}</div>
          <div class="bm-pin-note-text">${l}</div>
          <div class="bm-tooltip-arrow"></div>
        </div>
      `,r);let c=r.querySelector(".bm-pin-tooltip");return r.addEventListener("mouseenter",()=>{c&&(r.style.zIndex="50",c.style.opacity="1")}),r.addEventListener("mouseleave",()=>{c&&(r.style.zIndex="",c.style.opacity="0")}),r.addEventListener("click",d=>{d.stopPropagation(),bt(this.viewer,o.note)}),this.pinOverlay.appendChild(r),{el:r,range:o.range,note:o.note}}),n=o=>{let r=this.viewer?.plugin,a=r?.managers?.structure?.hierarchy?.current?.structures?.map(d=>d.cell?.obj?.data).filter(Boolean)||[];if(!r||!r.canvas3d||a.length===0){o>0?setTimeout(()=>n(o-1),300):console.warn("[BiomolecularViewer] Structure data not ready after retries. Pins hidden.");return}let l=e.map(d=>{let u=Math.floor((d.range.start+d.range.end)/2),p=d.note.chain_id||d.note.chain;if(d.note.region){let b=d.note.region.match(/^([A-Za-z0-9_]+)\s*\|/);b&&(p=b[1])}let h=d.note.component_id||d.note.residue_name;h&&!/^[A-Za-z0-9]{1,4}$/.test(h.trim())&&(h=void 0);let g=yt(a,u,p,h);return{el:d.el,pos:g,midRes:u,chainId:p,compId:h}}),c=()=>{try{let d=this.viewer?.plugin?.managers?.structure?.hierarchy?.current?.structures?.map(v=>v.cell?.obj?.data).filter(Boolean)||a,u=r.canvas3d;if(!u||!u.camera){this.pinAnimFrame=requestAnimationFrame(c);return}let p=u.camera,h=u?.webgl?.gl?.canvas||this.viewerTarget?.querySelector(".msp-layout-main")||this.pinOverlay,g=this.pinOverlay.getBoundingClientRect(),b=h?h.getBoundingClientRect():g,f=b.width,S=b.height,R=b.left-g.left,C=b.top-g.top;if(!f||!S){this.pinAnimFrame=requestAnimationFrame(c);return}let M=p.viewProjection;if(!M&&p.projection&&p.view){let v=p.projection,k=p.view,P=new Float32Array(16);for(let y=0;y<4;y++)for(let w=0;w<4;w++)P[w*4+y]=v[0+y]*k[w*4+0]+v[4+y]*k[w*4+1]+v[8+y]*k[w*4+2]+v[12+y]*k[w*4+3];M=P}if(M)for(let v of l){!v.pos&&d.length>0&&(v.pos=yt(d,v.midRes,v.chainId,v.compId));let k=_n(v.pos,M,f,S);k&&k.visible?(v.el.style.left=k.sx+R+"px",v.el.style.top=k.sy+C+"px",v.el.style.width="24px",v.el.style.height="24px",v.el.style.opacity="1"):v.el.style.opacity="0"}}catch(d){console.warn("[BiomolecularViewer] Pin update error:",d)}this.pinAnimFrame=requestAnimationFrame(c)};this.pinAnimFrame=requestAnimationFrame(c)};n(20)}async reconcile(t,e){if(this.context=e,this.currentConvId=e.getConversationId(),this.settledStateKey=null,!this.viewer)throw new Error("Viewer is not initialized.");this.reconcilePhase="reconciling",this.lastState=t;let n=!1;try{let o=await this.reconcileStructure(t);return n=o.status==="rendered",o}finally{if(this.reconcilePhase==="reconciling"){this.reconcilePhase="settled";let o=n&&X(this.lastState)===this.renderedStructureKey;this.settledStateKey=o?this.getStateKey(this.lastState):null,(!n||o)&&this.moduleHost.observe(this.lastState),n&&this.earlyModuleError&&(this.container?.dispatchEvent(this.earlyModuleError),this.earlyModuleError=null)}}}async reconcileStructure(t){this.eventSuppressionDepth++;try{let e=typeof t.id=="string"&&t.id.trim()||void 0,n=typeof t.path=="string"&&t.path.trim()||void 0,o=typeof t.filename=="string"&&t.filename.trim()||void 0,r=typeof t.uniprot_id=="string"&&t.uniprot_id.trim()||void 0,s=typeof t.url=="string"&&t.url.trim()||void 0;if(t.id==null&&!n&&!o&&!r&&!s&&!t.source){this.cleanupAll(),this.viewer?.plugin&&this.viewer.plugin.clear(),this.currentId=null,this.loadedKey="",this.renderedStructureKey="",this.currentWorkspacePath="",this.currentSource=void 0,this.userNotes=[],this.sceneHighlights=[],this.observedHighlights=[];let k=this.panelEl?.querySelector("#bm-workspace-select")||null;return this.loadWorkspaceFiles(k,void 0,!0),{status:"rendered"}}let a=(typeof t.source=="string"?t.source.toLowerCase():"")||"";if(a||(s?a="url":o?a="artifact":a="workspace"),a==="workspace"&&!n&&!o&&!e)throw new Error('Workspace source requires "path" property.');if(a==="artifact"&&!o&&!n&&!e)throw new Error('Artifact source requires "filename" property.');if(a==="url"&&!s&&!n)throw new Error('URL source requires "url" property.');let l=X(t),c=t.revision,d=l!==this.currentId||a!==this.currentSource||c!==this.loadedRevision,u=Ie(t,l),p=ct(t,l);this.idFloor=Math.max(this.idFloor,lt(t,l)),this.applySceneAnnotationsFlag(u,d),typeof u.confidence=="boolean"?this.plddt.legendVisible=u.confidence:d&&(this.plddt.legendVisible=!0),d&&(this.components={...$e});let h=u.components;if(h&&typeof h=="object"){let k=h;for(let P of ce)typeof k[P.key]=="boolean"&&(this.components[P.key]=k[P.key])}this.updateComponentChips();let g=typeof u.style=="string"?u.style.trim().toLowerCase():"",f=Kn.includes(g)?g:"";if(d){this.cleanupAll(),this.renderedStructureKey="",this.currentPreset=f||"cartoon";let k=this.sidePanel();k&&(k.representation=this.currentPreset);let P="",y=l,w="mmcif";if(a==="workspace"){let x=n||o||"";this.currentWorkspacePath=x,w=x.toLowerCase().endsWith(".cif")||x.toLowerCase().endsWith(".mmcif")?"mmcif":"pdb",y=x.split("/").pop()||x,P=`./biomolecular/workspace-file?conversationId=${encodeURIComponent(this.currentConvId||"")}&path=${encodeURIComponent(x)}`}else if(a==="artifact"){let x=o||n||"";this.currentWorkspacePath=x,w=x.toLowerCase().endsWith(".cif")||x.toLowerCase().endsWith(".mmcif")?"mmcif":"pdb",y=x,P=`./api/artifact?conversationId=${encodeURIComponent(this.currentConvId||"")}&filename=${encodeURIComponent(x)}`}else if(a==="rcsb"||a==="pdb"){let x=(e||n||o||"").toUpperCase();this.currentWorkspacePath="",w="mmcif",y=x,P=`https://files.rcsb.org/download/${encodeURIComponent(x)}.cif`}else if(a==="alphafold"){let x=r||e||n||o||"";this.currentWorkspacePath="",w="mmcif",y=x,P=`https://alphafold.ebi.ac.uk/files/AF-${encodeURIComponent(x)}-F1-model_v4.cif`}else if(a==="url"||s){let x=s||n||"";this.currentWorkspacePath="",w=x.toLowerCase().endsWith(".cif")||x.toLowerCase().endsWith(".mmcif")?"mmcif":"pdb",y=x.split("/").pop()||x,P=x}else{let x=n||o||e||"";this.currentWorkspacePath=x,w=x.toLowerCase().endsWith(".cif")||x.toLowerCase().endsWith(".mmcif")?"mmcif":"pdb",y=x.split("/").pop()||x,P=`./biomolecular/workspace-file?conversationId=${encodeURIComponent(this.currentConvId||"")}&path=${encodeURIComponent(x)}`}let E=await this.loadStructureAndShow(P,y,a,w);if(this.loadedKey=l,E.status==="failed")return this.currentId=null,this.currentSource="",E;this.currentId=l,this.currentSource=a,this.loadedRevision=c,this.renderedStructureKey=l}else await this.reapplyVisualOverlays();if(this.loadedKey=l,f&&f!==this.currentPreset&&await this.setStyle(f),dn(p)){let k=this.resolvePendingChains(p);k!==p&&(this.sendStructurePatch(this.selectionsPatchFor(k,p),l),p=[...k])}this.sceneSelections=p;let S=qe(p);this.userNotes=S,this.mountViewportCustomControls(),(d||this.notesRenderKey()!==this.renderedNotesKey)&&(typeof this.renderUserNotes=="function"?await this.renderUserNotes():await this.update3DMarkers()),this.plddt.ensureControls(),await this.syncComponentVisibilityWithHierarchy();let C=Oe(p),M=JSON.stringify(me(C))!==JSON.stringify(me(this.sceneHighlights));this.sceneHighlights=C,M&&await this.applyHighlights(),this.syncObservedToScene();let v=this.panelEl?.querySelector("#bm-workspace-select")||null;return this.loadWorkspaceFiles(v,void 0,!0),{status:"rendered"}}finally{this.eventSuppressionDepth--}}applySceneAnnotationsFlag(t,e){typeof t.annotations=="boolean"?this.annotationsVisible=t.annotations:e&&(this.annotationsVisible=!1)}async destroy(){if(this.cleanupAll(),this.viewer){try{this.viewer.plugin&&(this.viewer.plugin.clear(),this.viewer.plugin.dispose())}catch(t){console.warn("[BiomolecularViewer] Error disposing viewer:",t)}this.viewer=null}this.pinAnimFrame&&(cancelAnimationFrame(this.pinAnimFrame),this.pinAnimFrame=null),this.pinOverlay&&(this.pinOverlay.remove(),this.pinOverlay=null),this.sequenceRowObserver?.disconnect(),this.sequenceRowObserver=null;for(let t of this.pluginSubs)try{t.unsubscribe()}catch{}this.pluginSubs=[],this.currentWorkspacePath="",this.currentAnnotations=null,this.lastState={},this.loadedKey="",this.userNotes=[],this.sceneSelections=[],this.sceneHighlights=[],this.observedHighlights=[],this.lastPaintedRibbons=[],this.userHighlightDebounceTimer&&(clearTimeout(this.userHighlightDebounceTimer),this.userHighlightDebounceTimer=null),document.removeEventListener("keydown",this.onDocumentKeyDown),this.selectedRanges=[],this.selectedRangesDebounceTimer&&(clearTimeout(this.selectedRangesDebounceTimer),this.selectedRangesDebounceTimer=null),this.postedSelectedRanges="[]",this.panelEl=null,this.panelStatus=void 0,this.context=null,this.moduleHost.destroy(),this.reconcilePhase="unsettled",this.earlyModuleError=null,this.settledStateKey=null,this.renderedStructureKey="",this.plddtCache=null,this.currentId=null,this.currentSource=void 0,this.currentConvId=null,this.isMounted=!1,this.container&&(this.container.textContent="",this.container=null)}};Ye({factory:i=>new Be(i)},{logPrefix:"BiomolecularStructureViewer"});
