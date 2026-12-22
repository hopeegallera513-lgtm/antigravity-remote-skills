var ql=Object.defineProperty;var Jl=Object.getOwnPropertyDescriptor;var x=(n,e,t,r)=>{for(var i=r>1?void 0:r?Jl(e,t):e,o=n.length-1,s;o>=0;o--)(s=n[o])&&(i=(r?s(e,t,i):s(i))||i);return r&&i&&ql(e,t,i),i};function F(n,e,t){let r=document.createElement(n);return r.className=e,t!==void 0&&(r.textContent=t),r}var ee=class n extends Event{constructor(t,r){super(n.TYPE,{bubbles:!0,composed:!0});this.errorMessage=t;this.details=r}static{this.TYPE="viewer-error"}};var lo="/api/events",co="/api/mutate",uo="/api/notify";function Zl(n){try{let e=n instanceof Request?n.url:n;return new URL(e,window.location.href)}catch{return null}}function Ql(n){return n.origin!=="null"&&window.location.origin!=="null"?n.origin===window.location.origin:n.protocol===window.location.protocol&&n.host===window.location.host}function Ve(n,e){let t=Zl(n);if(!t||!Ql(t))return fetch(n,e);let r=window.sidecar;if(typeof r?.fetch=="function")return r.fetch(n,e);if(typeof n=="string"||n instanceof URL){let i=new URLSearchParams(window.location.search).get("token");return i&&t.searchParams.set("token",i),fetch(t.toString(),e)}return fetch(n,e)}import{css as z,html as y,LitElement as V,nothing as E,render as K}from"lit";import{customElement as ec,property as Ln}from"lit/decorators";var Pr="agys-dismiss",_e=class extends V{constructor(){super(...arguments);this.message="";this.details="";this.dismissible=!1;this.tone="error"}connectedCallback(){super.connectedCallback(),this.syncEmpty()}willUpdate(){this.syncEmpty()}updated(){this.syncActionTone()}syncEmpty(){this.toggleAttribute("empty",!this.message)}syncActionTone(){let t=this.shadowRoot?.querySelector('slot[name="action"]');if(!t)return;let r=this.tone==="warning"?"warn":"danger";for(let i of t.assignedElements({flatten:!0})){let o=i.localName==="agys-button"?[i]:i.querySelectorAll("agys-button");for(let s of o)s.getAttribute("variant")!==r&&s.setAttribute("variant",r)}}onDismiss(){this.dispatchEvent(new CustomEvent(Pr,{bubbles:!0,composed:!0}))}render(){let t=this.tone==="warning"?"status":"alert";return y`<div class="alert" role=${t} part="alert">${this.renderContent()}</div>`}renderContent(){return this.message?y`
      <div class="body">
        <div class="message">${this.message}</div>
        ${this.renderDetails()}
      </div>
      <slot name="action" @slotchange=${this.syncActionTone}></slot>
      ${this.renderDismiss()}
    `:E}renderDetails(){return this.details?y`<div class="details">${this.details}</div>`:E}renderDismiss(){return this.dismissible?y`<button type="button" class="dismiss" @click=${this.onDismiss}>Dismiss</button>`:E}};_e.styles=z`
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
  `,x([Ln({type:String})],_e.prototype,"message",2),x([Ln({type:String})],_e.prototype,"details",2),x([Ln({type:Boolean})],_e.prototype,"dismissible",2),x([Ln({type:String,reflect:!0})],_e.prototype,"tone",2),_e=x([ec("agys-alert")],_e);var po=1e3,tc=3e4,Tr=window.location.href;function ho(n){return typeof n=="object"&&n!==null&&!Array.isArray(n)}function nc(n){return ho(n)?ho(n.state):!1}function fo(n,e){let t=null,r=!1;function i(l,c){let d=new URL(l,Tr);for(let[p,h]of Object.entries(c))d.searchParams.set(p,h);let u=e?.();return u&&d.searchParams.set("conversationId",u),d.href}async function o(){if(!r){r=!0;try{for(;t!=null;){let l=t;t=null;try{await n(l)}catch(c){console.error("[Sidecar UI] Error applying state update:",c)}}}finally{r=!1}}}let s=po;function a(){let l=new URLSearchParams(window.location.search).get("token"),c=new EventSource(i(`.${lo}`,l?{token:l}:{})),d=!1;c.onopen=()=>{s=po},c.onmessage=u=>{let p;try{p=JSON.parse(u.data)}catch(h){console.error("[Sidecar UI] Error parsing SSE state event:",h);return}nc(p)&&(t={...p.state},o())},c.onerror=()=>{!d&&c.readyState===EventSource.CLOSED&&(d=!0,c.close(),console.warn(`[Sidecar UI] SSE connection lost, retrying in ${s}ms`),setTimeout(()=>{s=Math.min(s*2,tc),a()},s))}}a()}async function yo(n){let e=await Ve(new URL(`.${co}`,Tr).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(n)});if(e&&!e.ok)throw new Error(`Failed to post state: HTTP ${e.status}`)}async function go(n,e){let t=e?{message:n,conversationId:e}:{message:n},r=await Ve(new URL(`.${uo}`,Tr).href,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(t)});if(r&&!r.ok)throw new Error(`Failed to notify agent: HTTP ${r.status}`)}var rc=.4;function ic(n){let e=t=>{let r=t/255;return r<=.03928?r/12.92:((r+.055)/1.055)**2.4};return .2126*e(n.r)+.7152*e(n.g)+.0722*e(n.b)}function En(){if(typeof document<"u"){let n=document.documentElement,e=Yt(getComputedStyle(n).getPropertyValue("--background"));if(e)return ic(e)<rc;if(n.classList.contains("dark")||n.getAttribute("data-theme")==="dark")return!0;if(n.classList.contains("light")||n.getAttribute("data-theme")==="light")return!1}return typeof window<"u"&&window.matchMedia?window.matchMedia("(prefers-color-scheme: dark)").matches:!1}function Yt(n){if(!n)return null;let e=n.trim(),t=e.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(t)return{r:+`0x${t[1]}`,g:+`0x${t[2]}`,b:+`0x${t[3]}`,a:Math.round(+`0x${t[4]}`/255*100)/100};let r=e.match(/^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i);if(r)return{r:+`0x${r[1]}`,g:+`0x${r[2]}`,b:+`0x${r[3]}`};let i=e.match(/^#?([a-f\d])([a-f\d])([a-f\d])([a-f\d])$/i);if(i)return{r:+`0x${i[1]}${i[1]}`,g:+`0x${i[2]}${i[2]}`,b:+`0x${i[3]}${i[3]}`,a:Math.round(+`0x${i[4]}${i[4]}`/255*100)/100};let o=e.match(/^#?([a-f\d])([a-f\d])([a-f\d])$/i);if(o)return{r:+`0x${o[1]}${o[1]}`,g:+`0x${o[2]}${o[2]}`,b:+`0x${o[3]}${o[3]}`};let s=e.match(/^rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*(\d+(?:\.\d+)?|\.\d+))?\s*\)$/i);if(s){let a={r:Number(s[1]),g:Number(s[2]),b:Number(s[3])};return s[4]!==void 0&&(a.a=Number(s[4])),a}return oc(e)}function oc(n){if(typeof document>"u"||typeof CSS>"u"||!CSS.supports("color",n))return null;let e=document.createElement("canvas");e.width=1,e.height=1;let t=e.getContext("2d",{willReadFrequently:!0});if(!t)return null;t.fillStyle=n,t.fillRect(0,0,1,1);let[r,i,o,s]=t.getImageData(0,0,1,1).data;return{r,g:i,b:o,a:s/255}}function mo(n){n.toggleAttribute("data-follow-host",!0),n.dataset.theme=En()?"dark":"light"}var sc={r:16,g:16,b:16},ac={r:250,g:250,b:250};function xn(n=sc,e=ac){if(typeof document<"u"){let t=getComputedStyle(document.documentElement),r=t.getPropertyValue("--background").trim()||t.getPropertyValue("--canvas-bg").trim()||t.getPropertyValue("--card").trim();if(r){let i=Yt(r);if(i)return i}}return En()?n:e}function Ke(n){let e=getComputedStyle(n),t=Yt(e.backgroundColor),r=Yt(e.color)??{r:0,g:0,b:0};return{background:bo(t&&t.a!==0?t:xn()),ink:bo(r)}}function bo(n){return{r:n.r,g:n.g,b:n.b}}function lc(n){let e=null,t=null,r=null,i=null,o=()=>{i===null&&(typeof requestAnimationFrame<"u"?i=requestAnimationFrame(()=>{i=null,n(En(),xn())}):n(En(),xn()))};return typeof window<"u"&&window.matchMedia&&(e=window.matchMedia("(prefers-color-scheme: dark)"),t=()=>o(),e.addEventListener("change",t)),typeof MutationObserver<"u"&&typeof document<"u"&&(r=new MutationObserver(()=>o()),r.observe(document.documentElement,{attributes:!0,attributeFilter:["class","data-theme","style"]})),()=>{i!==null&&typeof cancelAnimationFrame<"u"&&(cancelAnimationFrame(i),i=null),e&&t&&(e.removeEventListener("change",t),e=null,t=null),r&&(r.disconnect(),r=null)}}function Ir(n,e){return mo(n),lc(()=>{mo(n),e?.()})}function Mr(n,e={}){let{canvasId:t="canvas",overlayId:r="ui-overlay",logPrefix:i="Sidecar"}=e,o=document.getElementById(t);if(!o)throw new Error(`Missing canvas container element (#${t}) in ui.html`);let s=o,a=s.querySelector(".canvas-placeholder"),l=F("div","viewer-host");s.appendChild(l);let c=document.getElementById(r);if(!c)throw new Error(`Missing overlay container element (#${r}) in ui.html`);let d=c,u=document.createElement("agys-alert");u.dismissible=!0,d.replaceChildren(u);function p(S,v=""){u.message=S,u.details=v}function h(){u.message="",u.details=""}u.addEventListener(Pr,h),s.addEventListener(ee.TYPE,S=>{S instanceof ee&&S.errorMessage&&p(S.errorMessage,S.details)});function f(S){return JSON.stringify(Object.keys(S).sort().map(v=>[v,S[v]]))}let g=null,m=null,b=null,w=window.location.href;async function P(S){let v=C.getConversationId(),k=v&&S.conversationId==null?{...S,conversationId:v}:S;await yo(k)}function M(S){go(S,C.getConversationId()||void 0).catch(v=>{console.warn(`[${i}] Failed to notify agent:`,v)})}let C={getConversationId:()=>{let S=window.sidecar&&window.sidecar.conversationId||"";if(S)return S;let v=new URLSearchParams(window.location.search);return v.get("conversationId")||v.get("convId")||""},baseUrl:w,postState:P,notify:M};function L(){if(g)return Promise.resolve(g);if(m)return m;l.replaceChildren(),b=null;let S=n.factory(C);return m=S.init(l).then(()=>(g=S,S),v=>{let k=v instanceof Error?v.message:String(v);return console.error(`[${i}] Viewer init failed:`,v),p("Viewer initialisation failed",k),M(`${i}: viewer initialisation failed: ${k}`),null}).finally(()=>{m=null,a?.remove()}),m}async function _(S){let v=await L();if(!v)return;try{v.stateUpdated?.(S)}catch(N){console.error(`[${i}] Viewer stateUpdated failed:`,N)}let k=v.getStateKey?.(S)??f(S);if(k===b)return;h();let O;try{O=await v.reconcile(S,C)}catch(N){let J=N instanceof Error?N.message:String(N);console.error(`[${i}] Reconciliation error:`,N),p(J,N instanceof Error?N.stack:void 0),O={status:"failed",message:J}}O.status==="rendered"?b=k:(b=null,M(`${i}: ${O.message}`))}Ir(document.body,()=>{try{g?.themeChanged?.()}catch(S){console.error(`[${i}] Viewer themeChanged failed:`,S)}}),window.__sidecarReady=!0,L(),fo(_,C.getConversationId),console.log(`[${i}] Viewer runner initialised.`)}function Rr(n,e,t=15e3){if(e())return Promise.resolve();let r=document.getElementById(n);return r instanceof HTMLScriptElement?new Promise((i,o)=>{let s=window.setTimeout(()=>{o(new Error(`Timed out after ${t}ms waiting for <script id="${n}">.`))},t);r.addEventListener("load",()=>{window.clearTimeout(s),i()},{once:!0}),r.addEventListener("error",()=>{window.clearTimeout(s),o(new Error(`Failed to load ${r.src||`<script id="${n}">`}.`))},{once:!0})}):Promise.reject(new Error(`Missing <script id="${n}"> in ui.html.`))}import{customElement as gc,property as Pn}from"lit/decorators";import{customElement as cc,property as Ze}from"lit/decorators";var Xt="agys-resize-start",wn="agys-resize",Wt="agys-resize-end",dc=16,Cn=24,te=class extends V{constructor(){super();this.orientation="vertical";this.grow="end";this.value=0;this.min=0;this.max=0;this.resetValue=NaN;this.resizing=!1;this.drag=null;this.onPointerDown=t=>{if(!(t.button!==0||this.drag)){t.preventDefault(),this.resizing=!0,this.dispatch(Xt),this.drag={pointerId:t.pointerId,startPos:this.position(t),startValue:this.value};try{this.setPointerCapture(t.pointerId)}catch{}}};this.onPointerMove=t=>{let r=this.drag;if(!r||t.pointerId!==r.pointerId)return;let i=this.position(t)-r.startPos;this.resizeTo(r.startValue+this.sign*i)};this.onPointerEnd=t=>{let r=this.drag;!r||t.pointerId!==r.pointerId||(this.drag=null,this.resizing=!1,this.dispatch(Wt))};this.onKeyDown=t=>{if(this.drag)return;let r=this.keyTarget(t);r&&(t.preventDefault(),this.dispatch(Xt),this.resizeTo(r(this.value)),this.dispatch(Wt))};this.onDoubleClick=()=>{this.drag||!Number.isFinite(this.resetValue)||(this.dispatch(Xt),this.value=this.clamp(this.resetValue),this.dispatch(wn,{reset:!0}),this.dispatch(Wt))};this.addEventListener("pointerdown",this.onPointerDown),this.addEventListener("pointermove",this.onPointerMove),this.addEventListener("pointerup",this.onPointerEnd),this.addEventListener("pointercancel",this.onPointerEnd),this.addEventListener("lostpointercapture",this.onPointerEnd),this.addEventListener("keydown",this.onKeyDown),this.addEventListener("dblclick",this.onDoubleClick)}connectedCallback(){super.connectedCallback(),this.setAttribute("role","separator"),this.hasAttribute("tabindex")||(this.tabIndex=0),!this.hasAttribute("aria-label")&&!this.hasAttribute("aria-labelledby")&&console.warn("<agys-resize-handle> needs an aria-label.")}willUpdate(){this.setAttribute("aria-orientation",this.orientation),this.setAttribute("aria-valuenow",String(Math.round(this.value))),this.setAttribute("aria-valuemin",String(Math.round(this.min))),this.setAttribute("aria-valuemax",String(Math.round(this.upperBound)))}get upperBound(){return Math.max(this.min,this.max)}get sign(){let t=this.grow==="end"?1:-1;return this.orientation==="vertical"&&getComputedStyle(this).direction==="rtl"?-t:t}position(t){return this.orientation==="vertical"?t.clientX:t.clientY}dispatch(t,r={}){this.dispatchEvent(new CustomEvent(t,{bubbles:!0,composed:!0,detail:{value:this.value,...r}}))}clamp(t){return Math.round(Math.min(Math.max(t,this.min),this.upperBound))}resizeTo(t){if(!Number.isFinite(t))return;let r=this.clamp(t);r!==this.value&&(this.value=r,this.dispatch(wn))}keyTarget(t){let r=dc*(t.shiftKey?4:1),i=this.orientation==="vertical";switch(t.key){case(i?"ArrowRight":"ArrowDown"):return o=>o+this.sign*r;case(i?"ArrowLeft":"ArrowUp"):return o=>o-this.sign*r;case"Home":return()=>this.min;case"End":return()=>this.upperBound;default:return null}}render(){return y`<div class="grip"></div><div class="pill"></div>`}};te.styles=z`
    /* A 9px hit area: one grid step either side of the 1px border. Under
       24px, but nothing else is clickable along the edge (WCAG 2.5.8
       spacing). */
    :host {
      position: absolute;
      z-index: 1;
      box-sizing: border-box;
      touch-action: none;
      outline: none;
    }

    :host([hidden]) {
      display: none;
    }

    :host([orientation='vertical']) {
      top: 0;
      bottom: 0;
      inset-inline-start: calc(-1 * var(--agys-space-1) - 1px);
      width: calc(2 * var(--agys-space-1) + 1px);
      cursor: col-resize;
    }

    :host([orientation='horizontal']) {
      left: 0;
      right: 0;
      top: calc(-1 * var(--agys-space-1) - 1px);
      height: calc(2 * var(--agys-space-1) + 1px);
      cursor: row-resize;
    }

    .grip {
      position: absolute;
      transition: background-color 0.15s ease, width 0.15s ease,
        height 0.15s ease, inset-inline-start 0.15s ease, top 0.15s ease;
    }

    :host([orientation='vertical']) .grip {
      top: 0;
      bottom: 0;
      inset-inline-start: var(--agys-space-1);
      width: 1px;
    }

    :host([orientation='horizontal']) .grip {
      left: 0;
      right: 0;
      top: var(--agys-space-1);
      height: 1px;
    }

    /* A 3px accent line centred on the border. */
    :host(:hover) .grip,
    :host(:focus-visible) .grip,
    :host([resizing]) .grip {
      background: var(--agys-accent);
    }

    :host([orientation='vertical']:hover) .grip,
    :host([orientation='vertical']:focus-visible) .grip,
    :host([orientation='vertical'][resizing]) .grip {
      inset-inline-start: calc(var(--agys-space-1) - 1px);
      width: 3px;
    }

    :host([orientation='horizontal']:hover) .grip,
    :host([orientation='horizontal']:focus-visible) .grip,
    :host([orientation='horizontal'][resizing]) .grip {
      top: calc(var(--agys-space-1) - 1px);
      height: 3px;
    }

    /* At rest, a short pill in the middle of the border shows it can be
       dragged. The accent line replaces it. */
    .pill {
      position: absolute;
      border-radius: var(--agys-radius-sm);
      background: var(--agys-ink-soft);
      transition: opacity 0.15s ease;
    }

    :host([orientation='vertical']) .pill {
      top: calc(50% - ${Cn/2}px);
      inset-inline-start: calc(var(--agys-space-1) - 1px);
      width: 3px;
      height: ${Cn}px;
    }

    :host([orientation='horizontal']) .pill {
      left: calc(50% - ${Cn/2}px);
      top: calc(var(--agys-space-1) - 1px);
      width: ${Cn}px;
      height: 3px;
    }

    :host(:hover) .pill,
    :host(:focus-visible) .pill,
    :host([resizing]) .pill {
      opacity: 0;
    }

    @media (prefers-reduced-motion: reduce) {
      .grip,
      .pill {
        transition: none;
      }
    }

    @media (forced-colors: active) {
      .pill {
        background: CanvasText;
      }

      :host(:hover) .grip,
      :host(:focus-visible) .grip,
      :host([resizing]) .grip {
        background: Highlight;
      }
    }
  `,x([Ze({type:String,reflect:!0})],te.prototype,"orientation",2),x([Ze({type:String})],te.prototype,"grow",2),x([Ze({type:Number})],te.prototype,"value",2),x([Ze({type:Number})],te.prototype,"min",2),x([Ze({type:Number})],te.prototype,"max",2),x([Ze({type:Number,attribute:"reset-value"})],te.prototype,"resetValue",2),x([Ze({type:Boolean,reflect:!0})],te.prototype,"resizing",2),te=x([cc("agys-resize-handle")],te);import{customElement as pc,property as ze}from"lit/decorators";import{styleMap as hc}from"lit/directives/style-map.js";import{customElement as uc,property as _r}from"lit/decorators";var Be=class extends V{constructor(){super(...arguments);this.name="";this.filled=!1}connectedCallback(){super.connectedCallback(),this.setAttribute("aria-hidden","true")}render(){return this.name}};Be.styles=z`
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
  `,x([_r({type:String})],Be.prototype,"name",2),x([_r({type:String,reflect:!0})],Be.prototype,"size",2),x([_r({type:Boolean,reflect:!0})],Be.prototype,"filled",2),Be=x([uc("agys-icon")],Be);var fc="agys-section-toggle",vo="agys-section-resize",yc=48,Z=class extends V{constructor(){super(...arguments);this.heading="";this.badge="";this.collapsed=!1;this.fill=!1;this.noncollapsible=!1;this.weight=1;this.minBodyHeight=yc;this.resizable=!1;this.ownerWeight=1;this.userChange=!1;this.onToggle=()=>{this.collapsed=!this.collapsed,this.dispatchEvent(new CustomEvent(fc,{bubbles:!0,composed:!0,detail:{heading:this.heading,collapsed:this.collapsed}}))}}get isCollapsed(){return this.collapsed&&!this.noncollapsible}get resetWeight(){return this.ownerWeight}get minResizeHeight(){return(this.renderRoot.querySelector("h2")?.getBoundingClientRect().height??0)+this.minBodyHeight}resizeWeight(t){t!==this.weight&&(this.userChange=!0,this.weight=t,this.applyWeight())}willUpdate(t){t.has("weight")&&!this.userChange&&(this.ownerWeight=this.weight),this.userChange=!1,this.applyWeight()}applyWeight(){this.style.flexGrow=this.fill&&!this.isCollapsed?String(this.weight):""}renderLabel(){return y`<span class="text" id="heading">${this.heading}</span>${this.badge?y`<span class="badge">${this.badge}</span>`:E}`}renderBar(){return this.noncollapsible?y`<div class="bar">${this.renderLabel()}</div>`:y`
      <button
        type="button"
        class="bar"
        aria-expanded=${this.isCollapsed?"false":"true"}
        aria-controls="body"
        @click=${this.onToggle}
      >
        ${this.renderLabel()}
        <agys-icon class="chevron" name="expand_less"></agys-icon>
      </button>
    `}renderHandle(){return this.resizable?y`
      <agys-resize-handle
        orientation="horizontal"
        grow="start"
        aria-label=${`Resize ${this.heading}`}
        aria-controls="body"
        title="Drag to resize; double-click to reset"
      ></agys-resize-handle>
    `:E}render(){return y`
      ${this.renderHandle()}
      <h2>${this.renderBar()}</h2>
      <div
        class="body"
        id="body"
        role=${this.fill?"region":E}
        aria-labelledby=${this.fill?"heading":E}
        tabindex=${this.fill?"0":E}
        style=${hc({minHeight:this.fill?`${this.minBodyHeight}px`:void 0})}
        ?hidden=${this.isCollapsed}
      >
        <slot></slot>
      </div>
    `}};Z.styles=z`
    :host {
      position: relative;
      display: flex;
      flex-direction: column;
      flex: none;
      min-height: 0;
    }

    :host([hidden]) {
      display: none;
    }

    /* Never shorter than its heading and its body's minimum. */
    :host([fill]) {
      flex: 1 1 0;
      min-height: auto;
    }

    :host([fill][collapsed]:not([noncollapsible])) {
      flex: none;
    }

    /* Centred on the bar's top border, which is inside this element. */
    agys-resize-handle {
      top: calc(-1 * var(--agys-space-1));
    }

    h2 {
      margin: 0;
      font: inherit;
    }

    .bar {
      display: flex;
      align-items: center;
      gap: var(--agys-space-1);
      box-sizing: border-box;
      width: 100%;
      min-height: calc(var(--agys-control-h) + var(--agys-space-1));
      padding: 0 var(--agys-space-2) 0 var(--agys-space-3);
      border: none;
      border-bottom: 1px solid var(--agys-rule);
      background: var(--agys-sunken);
      color: var(--agys-ink);
      font: 600 12px/16px var(--agys-font);
      text-align: start;
    }

    :host(:not(:first-child)) .bar {
      border-top: 1px solid var(--agys-rule);
    }

    /* The next section's top border separates it. */
    :host([collapsed]:not([noncollapsible]):not(:last-child)) .bar {
      border-bottom: none;
    }

    button.bar {
      cursor: pointer;
      transition: background-color 0.15s ease;
    }

    button.bar:hover {
      background: var(--agys-hover);
    }

    button.bar:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }

    .text {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .badge {
      flex: none;
      padding: 0 5px;
      border-radius: var(--agys-radius-sm);
      background: var(--agys-control);
      color: var(--agys-ink-soft);
      font: 500 11px/16px var(--agys-font-mono);
    }

    .chevron {
      flex: none;
      margin-inline-start: auto;
      color: var(--agys-ink-soft);
      transition: transform 0.2s ease;
    }

    :host([collapsed]) .chevron {
      transform: rotate(180deg);
    }

    .body {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-2);
      min-height: 0;
      padding: var(--agys-space-2) var(--agys-space-3);
    }

    .body[hidden] {
      display: none;
    }

    :host([fill]) .body {
      flex: 1 1 0;
      box-sizing: border-box;
      overflow-x: hidden;
      overflow-y: auto;
      scrollbar-width: thin;
      scrollbar-color: var(--agys-card-edge) transparent;
    }

    .body:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }

    @media (prefers-reduced-motion: reduce) {
      button.bar,
      .chevron {
        transition: none;
      }
    }
  `,x([ze({type:String})],Z.prototype,"heading",2),x([ze({type:String})],Z.prototype,"badge",2),x([ze({type:Boolean,reflect:!0})],Z.prototype,"collapsed",2),x([ze({type:Boolean,reflect:!0})],Z.prototype,"fill",2),x([ze({type:Boolean,reflect:!0})],Z.prototype,"noncollapsible",2),x([ze({type:Number})],Z.prototype,"weight",2),x([ze({type:Number,attribute:"min-body-height"})],Z.prototype,"minBodyHeight",2),x([ze({attribute:!1})],Z.prototype,"resizable",2),Z=x([pc("agys-sidebar-section")],Z);var mc="agys-sidebar-resize",So=300,bc=220,vc=640,Po=200;function Lo(n,e,t,r=0){let i=t;return r>0&&(i=Math.min(i,r-Po)),i=Math.max(i,e),Number.isFinite(n)?Math.round(Math.min(Math.max(n,e),i)):e}var ke=class extends V{constructor(){super();this.width=So;this.minWidth=bc;this.maxWidth=vc;this.resizing=!1;this.resetWidth=So;this.userChange=!1;this.startWidth=0;this.sectionDrag=null;this.sectionObserver=new MutationObserver(()=>{this.syncDividers()});this.onResizeStart=t=>{t.stopPropagation();let r=t.target;if(!(r instanceof te))return;let i=this.parentElement?.getBoundingClientRect().width??0,o=s=>Lo(s,this.minWidth,this.maxWidth,i);r.min=this.minWidth,r.max=o(this.maxWidth),r.value=o(this.width),r.resetValue=o(this.resetWidth),this.startWidth=this.width,this.resizing=r.resizing};this.onResize=t=>{t.stopPropagation();let{value:r}=t.detail;r!==this.width&&(this.userChange=!0,this.width=r,this.applyWidth())};this.onResizeEnd=t=>{t.stopPropagation(),this.resizing=!1,this.width!==this.startWidth&&this.fireResize()};this.onSlotChange=()=>{this.observeSections()};this.onSectionFocus=t=>{let r=this.sectionOf(t),i=t.composedPath()[0];r&&i instanceof te&&this.prepareDivider(r,i)};this.onSectionResizeStart=t=>{let r=this.sectionOf(t),i=t.composedPath()[0];!r||!(i instanceof te)||(t.stopPropagation(),this.sectionDrag=this.prepareDivider(r,i),this.resizing=this.sectionDrag!==null&&i.resizing)};this.onSectionResize=t=>{let r=this.sectionDrag;if(!r||this.sectionOf(t)!==r.below)return;t.stopPropagation();let{value:i,reset:o}=t.detail;if(o){r.below.resizeWeight(r.below.resetWeight),r.above.resizeWeight(r.above.resetWeight);return}let s=Co(Math.min(Math.max(r.weights*i/r.total,0),r.weights));r.below.resizeWeight(s),r.above.resizeWeight(Co(r.weights-s))};this.onSectionResizeEnd=t=>{let r=this.sectionDrag;if(!r||this.sectionOf(t)!==r.below)return;t.stopPropagation(),this.sectionDrag=null,this.resizing=!1;let[i,o]=r.startWeights;r.above.weight!==i&&wo(r.above),r.below.weight!==o&&wo(r.below)};this.addEventListener(Xt,this.onSectionResizeStart),this.addEventListener(wn,this.onSectionResize),this.addEventListener(Wt,this.onSectionResizeEnd),this.addEventListener("focusin",this.onSectionFocus)}willUpdate(t){t.has("width")&&!this.userChange&&(this.resetWidth=this.width),this.userChange=!1,this.applyWidth()}connectedCallback(){super.connectedCallback(),this.hasUpdated&&this.observeSections()}disconnectedCallback(){super.disconnectedCallback(),this.sectionObserver.disconnect()}get clampedWidth(){return Lo(this.width,this.minWidth,this.maxWidth)}applyWidth(){this.style.width=`${this.clampedWidth}px`,this.style.minWidth=`${this.minWidth}px`}fireResize(){this.dispatchEvent(new CustomEvent(mc,{bubbles:!0,composed:!0,detail:{width:this.width}}))}get sections(){return[...this.children].flatMap(t=>t instanceof Z?[t]:[])}observeSections(){this.sectionObserver.disconnect();for(let t of this.sections)this.sectionObserver.observe(t,{attributes:!0,attributeFilter:Sc});this.syncDividers()}syncDividers(){for(let t of this.sections)t.resizable=xo(t)!==null}sectionOf(t){let r=t.target;return r instanceof Z&&r.parentElement===this?r:null}prepareDivider(t,r){let i=xo(t);if(!i)return null;let o=t.getBoundingClientRect().height,s=i.getBoundingClientRect().height+o;if(s<=0)return null;let a=i.resetWeight+t.resetWeight;return r.value=Math.round(o),r.min=t.minResizeHeight,r.max=s-i.minResizeHeight,r.resetValue=a>0?s*t.resetWeight/a:NaN,{above:i,below:t,total:s,weights:i.weight+t.weight,startWeights:[i.weight,t.weight]}}render(){return y`
      <agys-resize-handle
        class="handle"
        orientation="vertical"
        grow="start"
        aria-label="Resize sidebar"
        aria-controls="content"
        title="Drag to resize; double-click to reset"
        .value=${this.clampedWidth}
        .min=${this.minWidth}
        .max=${this.maxWidth}
        .resetValue=${this.resetWidth}
        @agys-resize-start=${this.onResizeStart}
        @agys-resize=${this.onResize}
        @agys-resize-end=${this.onResizeEnd}
      ></agys-resize-handle>
      <div class="content" id="content">
        <slot @slotchange=${this.onSlotChange}></slot>
      </div>
    `}};ke.styles=z`
    :host {
      position: relative;
      box-sizing: border-box;
      display: flex;
      flex-direction: column;
      flex: none;
      align-self: stretch;
      min-height: 0;
      /* The inline min-width wins over this in a row too narrow for both. */
      max-width: calc(100% - ${Po}px);
      background: var(--agys-canvas);
      color: var(--agys-ink);
      border-inline-start: 1px solid var(--agys-rule);
      font-family: var(--agys-font);
      font-size: 12px;
    }

    :host([hidden]) {
      display: none;
    }

    :host([resizing]) {
      user-select: none;
    }

    .content {
      flex: 1 1 auto;
      min-height: 0;
      display: flex;
      flex-direction: column;
      overflow-x: hidden;
      overflow-y: auto;
      scrollbar-width: thin;
      scrollbar-color: var(--agys-card-edge) transparent;
    }
  `,x([Pn({type:Number})],ke.prototype,"width",2),x([Pn({type:Number,attribute:"min-width"})],ke.prototype,"minWidth",2),x([Pn({type:Number,attribute:"max-width"})],ke.prototype,"maxWidth",2),x([Pn({type:Boolean,reflect:!0})],ke.prototype,"resizing",2),ke=x([gc("agys-sidebar")],ke);var Sc=["collapsed","fill","hidden","noncollapsible"];function To(n){return n.collapsed&&!n.noncollapsible}function Eo(n){return n.fill&&!n.hidden&&!To(n)}function xo(n){if(!Eo(n))return null;for(let e=n.previousElementSibling;e;e=e.previousElementSibling)if(!(e instanceof HTMLElement&&e.hidden)){if(!(e instanceof Z))return null;if(Eo(e))return e;if(!To(e))return null}return null}function Co(n){return Math.round(n*1e3)/1e3}function wo(n){n.dispatchEvent(new CustomEvent(vo,{bubbles:!0,composed:!0,detail:{heading:n.heading,weight:n.weight}}))}import{customElement as Lc,property as Ec}from"lit/decorators";var xc=3e3,xt=class extends V{constructor(){super(...arguments);this.message="";this.timer=null}disconnectedCallback(){super.disconnectedCallback(),this.timer!==null&&this.clear()}show(t,{busy:r=!1}={}){this.cancelTimer(),this.message=t,!(!t||r)&&(this.timer=setTimeout(()=>{this.timer=null,this.message===t&&(this.message="")},xc))}clear(){this.cancelTimer(),this.message=""}cancelTimer(){this.timer!==null&&(clearTimeout(this.timer),this.timer=null)}render(){return y`<div class="status" role="status" part="status" title=${this.message||E}>${this.message}</div>`}};xt.styles=z`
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
  `,x([Ec({type:String})],xt.prototype,"message",2),xt=x([Lc("agys-status")],xt);var kr=[0,20],Io=3,Ct=0,Qe=20,Mo=22,Ro="/api/basemap/session",Ar="/api/basemap/tile",_o="/api/basemap/viewport",Dr=15e3,Ee=-180,pe=180,wt=-90,Pt=90,ae=360,qt=180,et=0,Te=1,Q=1,Or="Google Earth Engine",Tn="embedding_projection",Tt="alphaearth_satellite_embedding",jr="alphaearth_supervised_inference",ko="SATELLITE_EMBEDDING",Ao=4,Do=["#440154","#3b528b","#21918c","#5ec962","#fde725"],Nr=["#2563eb","#16a34a","#d97706","#dc2626","#0891b2","#9333ea","#ea580c","#0284c7","#db2777","#65a30d"],In="temporal",he="classification",fe="regression",It="name",Mt="count",tt="dataset_type",Oo="collection",jo="clipped",No="minZoom",Mn="mode",ye="task",$o="model",Ae="target_column",Rn="split_method",Jt="eval_mode",Fo="n_train",Vo="n_test",_n="code",nt="type",Zt="coordinates",rt="layers",it="metadata",Qt="title",He="method",Rt="axes",en="diagnostics",Ko="has_diagnostics",ot="dimensions",kn="layerStates",An="groupStates",_t="projections",$r="revision",Fr="order",Vr=Number.MAX_SAFE_INTEGER-1,xe="visible",Dn="colorBy",Bo="defaultColorBy",On="colorByExplicit",zo="metadataColumns",jn="hasClusterIds",Nn="opacity",Ho="epoch",Go="label",Uo="group",Yo="explainedVarianceRatio",kt="selectedIndices",At="vis_params",st="companion_column",Dt="classes",Kr="color",$n="index",Xo="min",Wo="max",qo="palette",Jo="explicit_min",Zo="explicit_max",Qo="saturation_modulated",es="confidence_min",ts="painted_feature_collection",ns="split",rs="stroke_color",is="fill_color",Br="color_by",zr="color_by_explicit",Hr="column_specs",De="Polygon",tn=4,ne="prediction",nn="prediction_confidence",at="confidence",Gr="samples_train",Ur="samples_test",os=[ne,nn,at,Gr,Ur],ss=["train","test"],H="pca",Ie="umap",Oe="tsne",le="all",Fn=[H,Ie,Oe],rn=1,Vn=-1,Yr=2,G="__cluster__",Y="__none__";var as="name:";function on(n){if(n.group!==void 0&&n.group.length>0)return`${as}${n.group}`;if(n.source!==void 0&&n.source.length>0)return n.source}function Ot(n){let e=new Map;for(let r of n){let i=on(r);if(i===void 0)continue;let o=e.get(i);o===void 0?e.set(i,[r]):o.push(r)}let t=[];for(let[r,i]of e){if(i.length<2)continue;let s=r.startsWith(as)?void 0:i[0].source;t.push({key:r,title:Cc(i,s),...s===void 0?{}:{source:s},members:i})}return t}function Cc(n,e){let t=n[0]?.group;if(t!==void 0&&t.length>0)return t;let r=n[0]?.labelPrefix;return r!==void 0&&r.length>0&&n.every(i=>i.labelPrefix===r)?r:e===void 0?"":wc(e)}function wc(n){let e=n.slice(n.lastIndexOf("/")+1),t=e.lastIndexOf("."),r=t>0?e.slice(0,t):e;return r.length>0?r:n}var qr="MultiPolygon";var Ls=2,Pc=4,Es=0,Jr="explicitMin",Zr="explicitMax",Qr="saturationModulated",xs="confidenceMin",ei="paintedFeatureCollection",Cs="strokeColor",ws="fillColor",Ps="targetColumn",Bn="companionColumn",sn="visParams",Tc=[[Jo,Jr],[Zo,Zr],[Qo,Qr],[es,xs],[ts,ei],[rs,Cs],[is,ws]],Ic=/^#?(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/,Mc=/^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\)$/i,Rc=/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/,je="_name",Kn="_code",Ts={aliceblue:15792383,antiquewhite:16444375,aqua:65535,aquamarine:8388564,azure:15794175,beige:16119260,bisque:16770244,black:0,blanchedalmond:16772045,blue:255,blueviolet:9055202,brown:10824234,burlywood:14596231,cadetblue:6266528,chartreuse:8388352,chocolate:13789470,coral:16744272,cornflowerblue:6591981,cornsilk:16775388,crimson:14423100,cyan:65535,darkblue:139,darkcyan:35723,darkgoldenrod:12092939,darkgray:11119017,darkgreen:25600,darkgrey:11119017,darkkhaki:12433259,darkmagenta:9109643,darkolivegreen:5597999,darkorange:16747520,darkorchid:10040012,darkred:9109504,darksalmon:15308410,darkseagreen:9419919,darkslateblue:4734347,darkslategray:3100495,darkslategrey:3100495,darkturquoise:52945,darkviolet:9699539,deeppink:16716947,deepskyblue:49151,dimgray:6908265,dimgrey:6908265,dodgerblue:2003199,firebrick:11674146,floralwhite:16775920,forestgreen:2263842,fuchsia:16711935,gainsboro:14474460,ghostwhite:16316671,gold:16766720,goldenrod:14329120,gray:8421504,green:32768,greenyellow:11403055,grey:8421504,honeydew:15794160,hotpink:16738740,indianred:13458524,indigo:4915330,ivory:16777200,khaki:15787660,lavender:15132410,lavenderblush:16773365,lawngreen:8190976,lemonchiffon:16775885,lightblue:11393254,lightcoral:15761536,lightcyan:14745599,lightgoldenrodyellow:16448210,lightgray:13882323,lightgreen:9498256,lightgrey:13882323,lightpink:16758465,lightsalmon:16752762,lightseagreen:2142890,lightskyblue:8900346,lightslategray:7833753,lightslategrey:7833753,lightsteelblue:11584734,lightyellow:16777184,lime:65280,limegreen:3329330,linen:16445670,magenta:16711935,maroon:8388608,mediumaquamarine:6737322,mediumblue:205,mediumorchid:12211667,mediumpurple:9662683,mediumseagreen:3978097,mediumslateblue:8087790,mediumspringgreen:64154,mediumturquoise:4772300,mediumvioletred:13047173,midnightblue:1644912,mintcream:16121850,mistyrose:16770273,moccasin:16770229,navajowhite:16768685,navy:128,oldlace:16643558,olive:8421376,olivedrab:7048739,orange:16753920,orangered:16729344,orchid:14315734,palegoldenrod:15657130,palegreen:10025880,paleturquoise:11529966,palevioletred:14381203,papayawhip:16773077,peachpuff:16767673,peru:13468991,pink:16761035,plum:14524637,powderblue:11591910,purple:8388736,rebeccapurple:6697881,red:16711680,rosybrown:12357519,royalblue:4286945,saddlebrown:9127187,salmon:16416882,sandybrown:16032864,seagreen:3050327,seashell:16774638,sienna:10506797,silver:12632256,skyblue:8900331,slateblue:6970061,slategray:7372944,slategrey:7372944,snow:16775930,springgreen:65407,steelblue:4620980,tan:13808780,teal:32896,thistle:14204888,tomato:16737095,turquoise:4251856,violet:15631086,wheat:16113331,white:16777215,whitesmoke:16119285,yellow:16776960,yellowgreen:10145074},ls="tileUrl",cs="attribution",_c="layerRole",kc="labelPrefix",lt="source",Ac="memberVisibility",ds="center",Xr="zoom",us="bounds",Wr="viewRevision",ps="showLabels",Dc="aoi",Oc="drawnAoi",jc="activeMethod",Nc="nSamples",$c="availableMethods",Fc="geoLocatedCount",Vc="PC",Kc="UMAP_",Bc="t-SNE_",zc=2,Hc=3,Gc="latitude",Uc="longitude",Yc="lat",Xc="lon",Wc=1e3,qc=10,Jc=.001,Zc=100,Qc=1,ed=3,td=/^(\d{4})-01-01\.\.(\d{4})-01-01$/;var nd=new Intl.NumberFormat("en-US");function Ce(n){return n>=Ee&&n<=pe?n:((n-Ee)%ae+ae)%ae+Ee}function W(n,e){let t=n;for(;t-e>pe;)t-=ae;for(;t-e<Ee;)t+=ae;return t}function q(n){return Math.max(wt,Math.min(Pt,n))}function an(n){return n.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;")}function me(n){return n instanceof Error?n.message:String(n)}function hs(n,e){if(n.length===0)return{ring:n,closed:!0};let t=e===void 0?n[0][0]:W(n[0][0],e),r=t,i=t!==n[0][0],o=[[t,n[0][1]]];for(let s=1;s<n.length;s++){let[a,l]=n[s],c=W(a,r);c!==a&&(i=!0),o.push([c,l]),r=c}return o[o.length-1][0]!==o[0][0]?{ring:n,closed:!1}:{ring:i?o:n,closed:!0}}function rd(n){let e=1/0,t=-1/0;for(let[r]of n)r<e&&(e=r),r>t&&(t=r);return(e+t)/2}function fs(n,e){if(n.length===0)return n;let{ring:t,closed:r}=hs(n[0]);if(!r)return n;let i=t,o=e!==void 0&&Number.isFinite(e),s=n.length>1||o?rd(i):0;if(o){let c=W(s,e)-s;c!==0&&(i=i.map(([d,u])=>[d+c,u]),s+=c)}if(n.length===1)return i===n[0]?n:[i];let a=i!==n[0],l=[i];for(let c=1;c<n.length;c++){let{ring:d}=hs(n[c],s);d!==n[c]&&(a=!0),l.push(d)}return a?l:n}function ve(n,e){if(n.type===De){let i=fs(n.coordinates,e);return i===n.coordinates?n:{type:De,coordinates:i}}let t=!1,r=n.coordinates.map(i=>{let o=fs(i,e);return o!==i&&(t=!0),o});return t?{type:qr,coordinates:r}:n}function R(n){return typeof n=="object"&&n!==null&&!Array.isArray(n)}function j(n,e){return n!==void 0&&Object.prototype.hasOwnProperty.call(n,e)?n[e]:void 0}function ln(n){return n==="__proto__"||n==="constructor"||n==="prototype"}function ce(n,e,t){ln(e)||Object.defineProperty(n,e,{value:t,enumerable:!0,configurable:!0,writable:!0})}function Is(n,e){let t={};return ce(t,n,e),t}function Ms(n){let e=n.replace(/[\\/]+$/,""),t=Math.max(e.lastIndexOf("/"),e.lastIndexOf("\\")),r=t>=0?e.slice(t+1):e;return r.length>0?r:n}function ni(n,e){let t={};for(let r of Object.keys(n))ce(t,r,n[r]);if(!R(e))return t;for(let r of Object.keys(e))ln(r)||(Object.prototype.hasOwnProperty.call(t,r)?R(t[r])&&ce(t,r,ni(t[r],e[r])):ce(t,r,null));return t}function ct(n,e){return Array.isArray(n)&&n.length===e&&n.every(t=>typeof t=="number"&&Number.isFinite(t))}function I(n){if(typeof n!="string")return;let e=n.trim();return e.length>0?e:void 0}function zn(n){if(!Array.isArray(n)||n.length===0)return;let e=[];for(let t of n){let r=I(t);if(r===void 0)return;e.push(r)}return e}function ie(n){return typeof n=="number"&&Number.isFinite(n)?n:void 0}function id(n){if(typeof n!="string")return;let e=n.trim();for(;e.endsWith(":");)e=e.slice(0,-1).trimEnd();return e.length>0?e:void 0}function ri(n){let e=ie(n);return e!==void 0&&Number.isInteger(e)&&e>=Es?e:void 0}function ii(n){return nd.format(n)}function Rs(n){let e=td.exec(n);return e!==null&&Number(e[2])===Number(e[1])+1?e[1]:n}function ut(n,e=!1){let t=Math.abs(n),r;return t===0?r="0.000":t>=Wc?r=t.toFixed(1):t>=qc?r=t.toFixed(2):t>=Jc?r=t.toFixed(3):r=t.toExponential(2),n<0?`-${r}`:e&&n>0?`+${r}`:r}function pt(n){let e=Math.abs(n);return e>=Zc?String(Number(n.toFixed(1))):e>=Qc?String(Number(n.toFixed(2))):String(Number(n.toPrecision(ed)))}function oe(n){return n.layerRole===Gr||n.layerRole===Ur||n.visParams?.paintedFeatureCollection===!0}function oi(n){if(oe(n)||n.metadata===void 0)return!1;let e=n.metadata[tt],t=n.metadata[Oo];return e===Tt||e===jr||typeof t=="string"&&t.toUpperCase().includes(ko)}function Hn(n){if(oe(n))return;let{metadata:e}=n;if(e===void 0)return;let t=e[No];if(typeof t=="number"&&Number.isInteger(t)&&t>=Ct&&t<=Qe)return t;if(e[jo]!==!0)return oi(n)?Ao:void 0}function Ge(n,e){let t=e?.get(n.name);return t!==void 0?t:n.visible!==!1&&(n.opacity??Q)>0}function od(n){return os.includes(n)?n:void 0}function sd(n){return ss.includes(n)?n:void 0}function _s(n){if(!R(n))return;let e=ie(n[Xo]),t=ie(n[Wo]);if(e!==void 0&&t!==void 0&&e>t)return;let r=typeof n[Jr]=="boolean"&&e!==void 0?n[Jr]:void 0,i=typeof n[Zr]=="boolean"&&t!==void 0?n[Zr]:void 0,o=zn(n[qo]),s=typeof n[Qr]=="boolean"?n[Qr]:void 0,a=ie(n[xs]),l=a!==void 0&&a>=et&&a<=Te?a:void 0,c=typeof n[ei]=="boolean"?n[ei]:void 0,d=sd(n[ns]),u=ri(n[Mt]),p=I(n[Cs]),h=I(n[ws]),f={...e===void 0?{}:{min:e},...t===void 0?{}:{max:t},...r===void 0?{}:{explicitMin:r},...i===void 0?{}:{explicitMax:i},...o===void 0?{}:{palette:o},...s===void 0?{}:{saturationModulated:s},...l===void 0?{}:{confidenceMin:l},...c===void 0?{}:{paintedFeatureCollection:c},...d===void 0?{}:{split:d},...u===void 0?{}:{count:u},...p===void 0?{}:{strokeColor:p},...h===void 0?{}:{fillColor:h}};return Object.keys(f).length>0?f:void 0}function ad(n){if(!R(n))return;let e={...n};for(let[t,r]of Tc)e[r]===void 0&&e[t]!==void 0&&(e[r]=e[t]);return _s(e)}function ld(n){if(!Array.isArray(n))return[];let e=[];for(let t of n){if(!R(t)||typeof t[It]!="string"||typeof t[ls]!="string")continue;let r=t[It].trim(),i=t[ls].trim();if(!r||!i)continue;let o=ie(t[Nn]),s=o!==void 0?Math.max(et,Math.min(Te,o)):void 0,a=_s(t[sn]),l=od(t[_c]),c=I(t[Ho]),d=I(t[Go]),u=id(t[kc]),p=I(t[Uo]),h={name:r,tileUrl:i,...s===void 0?{}:{opacity:s},...typeof t[xe]=="boolean"?{visible:t[xe]}:{},...typeof t[cs]=="string"?{attribution:t[cs]}:{},...a===void 0?{}:{visParams:a},...l===void 0?{}:{layerRole:l},...c===void 0?{}:{epoch:c},...d===void 0?{}:{label:d},...u===void 0?{}:{labelPrefix:u},...p===void 0?{}:{group:p},...R(t[it])?{metadata:t[it]}:{},...typeof t[lt]=="string"?{source:t[lt]}:{}};e.push(h)}return e}function cd(n){if(!R(n))return;let e={};for(let[t,r]of Object.entries(n)){let i=t.trim();if(!i||!R(r))continue;let o=typeof r[xe]=="boolean"?r[xe]:void 0,s=ie(r[Nn]),a=s!==void 0?Math.max(et,Math.min(Te,s)):void 0,l=typeof r[lt]=="string"?r[lt]:void 0;o===void 0&&a===void 0||(e[i]={...o===void 0?{}:{visible:o},...a===void 0?{}:{opacity:a},...l===void 0?{}:{source:l}})}return Object.keys(e).length>0?e:void 0}function dd(n){if(!R(n))return;let e={};for(let[t,r]of Object.entries(n)){let i=t.trim();if(!i||!R(r))continue;let o=typeof r[xe]=="boolean"?r[xe]:void 0,s=ie(r[Nn]),a=s!==void 0?Math.max(et,Math.min(Te,s)):void 0,l=typeof r[lt]=="string"?r[lt]:void 0,c=ud(r[Ac]);o===void 0&&a===void 0&&c===void 0||ce(e,i,{...o===void 0?{}:{visible:o},...a===void 0?{}:{opacity:a},...l===void 0?{}:{source:l},...c===void 0?{}:{memberVisibility:c}})}return Object.keys(e).length>0?e:void 0}function ud(n){if(!R(n))return;let e={};for(let[t,r]of Object.entries(n))typeof r=="boolean"&&ce(e,t,r);return Object.keys(e).length>0?e:void 0}function pd(n,e,t){let r=new Map;for(let o of Ot(n)){let s=j(t,o.key);if(s?.opacity!==void 0&&(s.source===void 0||o.source===void 0||s.source===o.source))for(let a of o.members)r.set(a.name,s.opacity)}let i=new Map;for(let o of n){let s=j(e,o.name),a=s!==void 0&&s.source===o.source?s:void 0,l=a?.visible!==void 0?a.visible:o.visible!==!1,c=a?.opacity??o.opacity??Q,d=r.get(o.name)??Q;i.set(o.name,l&&c*d>0)}return i}function hd(n){let e=n[0],t;for(let r=1;r<n.length-1;r++){let i=n[r];if(!(i[0]===e[0]&&i[1]===e[1])){if(t===void 0)t=i;else if(i[0]!==t[0]||i[1]!==t[1])return!0}}return!1}function fd(n){if(!Array.isArray(n)||n.length<tn||!n.every(r=>ct(r,Ls)))return!1;for(let[r,i]of n)if(r<Ee||r>pe||i<wt||i>Pt)return!1;let e=n[0],t=n[n.length-1];return e[0]===t[0]&&e[1]===t[1]&&hd(n)}function ys(n){return Array.isArray(n)&&n.length>0&&n.every(e=>fd(e))}function gs(n){if(!R(n))return;let e=n[nt],t=n[Zt];if(e===De&&ys(t))return{type:De,coordinates:t};if(e===qr&&Array.isArray(t)&&t.length>0&&t.every(r=>ys(r)))return{type:qr,coordinates:t}}function jt(n){switch(n){case H:case Ie:case Oe:return n;default:return}}function si(n){return n===le?le:jt(n)}function ai(n){if(n===zc||n===Hc)return n}function ks(n,e){let t=n===H?Vc:n===Ie?Kc:Bc,r=[];for(let i=1;i<=e;i++)r.push(`${t}${i}`);return r}function Nt(n){return n.method===le?H:n.method}function Gn(n){let e=n.allTrajectories?.[n.activeMethod];return e!==void 0?e:n.activeMethod===Nt(n)?n.trajectories??[]:[]}function re(n){if(typeof n=="number")return Number.isFinite(n)?n:void 0;if(typeof n=="string"){let e=n.trim();if(e.length===0)return;let t=Number(e);return Number.isFinite(t)?t:void 0}}function cn(n,e){let t=re(n[$n])??e,r=String(Math.round(t)),i=n[_n],o=re(i),s=o!==void 0?String(o):I(i)??r,a=I(n[It])??`Class ${s}`;return{codeText:s,shortCode:o===void 0&&s===a?r:s,name:a}}function As(n){let e,t,r,i;for(let[a,l]of Object.entries(n)){let c=a.toLowerCase();c===Gc&&e===void 0?e=re(l):c===Uc&&t===void 0?t=re(l):c===Yc&&r===void 0?r=re(l):c===Xc&&i===void 0&&(i=re(l))}let o=t??i,s=e??r;return o===void 0||s===void 0||o<Ee||o>pe||s<wt||s>Pt?null:[o,s]}function li(n,e){if(!(!ct(n,e)||n.some(t=>t<0)))return n}function yd(n){if(!Array.isArray(n)||n.length===0)return;let e=new Set;for(let t of n){let r=jt(t);if(r===void 0||e.has(r))return;e.add(r)}return Fn.filter(t=>e.has(t))}function gd(n,e){if(!Array.isArray(n))return;let t=new Set,r=[];for(let i of n){if(typeof i!="number"||!Number.isInteger(i)||i<0||i>=e)return;t.has(i)||(t.add(i),r.push(i))}return r}function md(n){if(!Array.isArray(n))return;let e=[];for(let t of n){let r=I(t);if(r===void 0||Xn(r))return;e.push(r)}return e}var X=Symbol("invalidOptional");function ge(n,e){if(n===void 0)return;let t=e(n);return t===void 0?X:t}function ti(n){return typeof n=="number"&&Number.isSafeInteger(n)&&n>0&&n<=Vr?n:void 0}function bd(n){if(!R(n))return;let e=I(n[lt]),t=ti(n[Fr]),r=I(n[Qt]),i=si(n[He]),o=jt(n[jc]),s=ai(n[ot]);if(e===void 0||t===void 0||r===void 0||i===void 0||o===void 0||s===void 0)return;let a=ge(n[$r],ti);if(a===X)return;let l=ge(n[xe],C=>typeof C=="boolean"?C:void 0);if(l===X)return;let c=zn(n[Rt]);if(c===void 0||c.length!==s)return;let d=ie(n[Nc]);if(d===void 0||!Number.isInteger(d)||d<rn)return;let u=yd(n[$c]);if(u===void 0)return;if(i===le){if(!u.includes(H)||!u.includes(o))return}else if(u.length!==1||u[0]!==i||o!==i)return;let p=ie(n[Fc]);if(p===void 0||!Number.isInteger(p)||p<0||p>d)return;let h=ge(n[Dn],I);if(h===X)return;let f=ge(n[Yo],C=>li(C,s));if(f===X)return;let g=ge(n[en],C=>R(C)?C:void 0);if(g===X)return;let m=ge(n[Bo],I);if(m===X)return;let b=ge(n[On],C=>typeof C=="boolean"?C:void 0);if(b===X)return;let w=ge(n[zo],md);if(w===X)return;let P=ge(n[jn],C=>typeof C=="boolean"?C:void 0);if(P===X)return;let M=ge(n[kt],C=>gd(C,d));if(M!==X)return{source:e,...a===void 0?{}:{revision:a},order:t,...l===void 0?{}:{visible:l},title:r,method:i,activeMethod:o,dimensions:s,axes:c,nSamples:d,availableMethods:u,geoLocatedCount:p,...h===void 0?{}:{colorBy:h},...m===void 0?{}:{defaultColorBy:m},...b===void 0?{}:{colorByExplicit:b},...w===void 0?{}:{metadataColumns:w},...P===void 0?{}:{hasClusterIds:P},...f===void 0?{}:{explainedVarianceRatio:f},...g===void 0?{}:{diagnostics:g},...M===void 0?{}:{selectedIndices:M}}}function vd(n){let e={};if(!R(n))return e;for(let t of Object.keys(n)){if(ln(t))continue;let r=bd(n[t]);r===void 0||r.source!==t||ce(e,r.source,r)}return e}function de(n){let e=I(n);if(e===void 0)return;if(Ic.test(e))return e.startsWith("#")?e:`#${e}`;let t=e.toLowerCase();return Object.prototype.hasOwnProperty.call(Ts,t)?t:void 0}function Sd(n){return n.length===4||n.length===5?[+`0x${n[1]}`*17,+`0x${n[2]}`*17,+`0x${n[3]}`*17]:[+`0x${n.slice(1,3)}`,+`0x${n.slice(3,5)}`,+`0x${n.slice(5,7)}`]}function Un(n){let e=de(n);if(e!==void 0){if(e.startsWith("#"))return Sd(e);let s=Ts[e];return[s>>>16&255,s>>>8&255,s&255]}if(typeof n!="string")return;let t=Mc.exec(n.trim());if(!t)return;let r=Number(t[1]),i=Number(t[2]),o=Number(t[3]);if(!(r>255||i>255||o>255))return[r,i,o]}function Yn(n){if(!Array.isArray(n)||n.length===0)return;let e=[],t=[];for(let r of n){let i=de(r);if(i===void 0)return;let o=Un(i);if(o===void 0)return;e.push(i),t.push(o)}return e.length===1&&(e.push(e[0]),t.push(t[0])),{css:`linear-gradient(to right, ${e.join(", ")})`,rgbStops:t}}function Ds(n){return Yn(n)?.css}function Me(n){if(typeof n=="number")return Number.isFinite(n)?Number.isInteger(n)?n:String(n):void 0;if(typeof n=="boolean")return n?1:0;if(typeof n=="string"){let e=n.trim();if(e.length===0)return;if(Rc.test(e)){let t=Number(e);if(Number.isFinite(t)&&Number.isInteger(t))return t}return e}}function Ue(n){let e=Me(n);return typeof e=="number"?`n:${e}`:`s:${String(e??"").trim().toLowerCase()}`}function ms(n){let e=Me(n);return typeof e=="number"?e:void 0}function dn(n,e){let t=ms(n),r=ms(e);if(t!==void 0&&r!==void 0)return t-r;if(t!==void 0)return-1;if(r!==void 0)return 1;let i=String(n),o=String(e);return i<o?-1:i>o?1:0}function Os(n){return n===he||n===fe?n:void 0}function js(n){if(!Array.isArray(n)||n.length===0)return;let e=[];for(let t of n){if(!R(t))return;let r;if(t[$n]!==void 0){let c=ie(t[$n]);if(c===void 0||!Number.isInteger(c)||c<0)return;r=c}let i;if(t[It]!==void 0&&(i=I(t[It]),i===void 0))return;let o;if(t[_n]!==void 0){if(o=Me(t[_n]),o===void 0)return}else r!==void 0?o=r:i!==void 0&&(o=Me(i));if(o===void 0)return;let s=i??String(o),a;if(t[Mt]!==void 0){let c=ie(t[Mt]);if(c===void 0||!Number.isInteger(c)||c<Es)return;a=c}let l;if(t[Kr]!==void 0&&(l=de(t[Kr]),l===void 0))return;e.push({code:o,name:s,...a===void 0?{}:{count:a},...l===void 0?{}:{color:l},...r===void 0?{}:{index:r}})}return e}function Ld(n){if(n===void 0)return;if(!R(n))return X;if(Object.keys(n).length===0)return;let e=ad(n);if(e===void 0)return X;if(e.palette===void 0)return e;let t=[];for(let r of e.palette){let i=de(r);if(i===void 0)return X;t.push(i)}return{...e,palette:t}}function Ns(n,e){if(!R(n))return;let t=Os(n[ye]);if(t===void 0)return;let r=n[Ae]!==void 0?n[Ae]:n[Ps],i=ge(r,I);if(i===X)return;let o=i??e;if(o===void 0)return;let s=n[st]!==void 0?n[st]:n[Bn],a=ge(s,I);if(a===X)return;let l=n[At]!==void 0?n[At]:n[sn],c=Ld(l);if(c===X)return;let d=ge(n[Dt],js);if(d!==X&&!(t===he&&(d===void 0||d.length===0)))return{task:t,targetColumn:o,...a===void 0?{}:{companionColumn:a},...c===void 0?{}:{visParams:c},...d===void 0?{}:{classes:d}}}function $s(n){if(!R(n))return;let e=Object.entries(n);if(e.length===0)return;let t={};for(let[r,i]of e){let o=r.trim();if(o.length===0||o==="__proto__"||Object.prototype.hasOwnProperty.call(t,o))return;let s=Ns(i,o);if(s===void 0)return;Object.defineProperty(t,o,{value:s,enumerable:!0,configurable:!0,writable:!0})}return t}function Xn(n){return n===G||n===Y||n==="__proto__"}function Fs(n,e){if(n[ye]===void 0)return;let t=n[Ae]!==void 0?n[Ae]:n[Ps],r=t===void 0?void 0:I(t);if(t!==void 0&&r===void 0)return;let i=r??I(e);if(i===void 0||Xn(i))return;let o=Ns({[ye]:n[ye],[Ae]:i,...n[st]===void 0?{}:{[st]:n[st]},...n[Bn]===void 0?{}:{[Bn]:n[Bn]},...n[At]===void 0?{}:{[At]:n[At]},...n[sn]===void 0?{}:{[sn]:n[sn]},...n[Dt]===void 0?{}:{[Dt]:n[Dt]}});return o===void 0?void 0:{[o.targetColumn]:o}}function dt(n){let e=n.trim();if(e.length===0)return[];let t=e.toLowerCase();if(t.endsWith(je)&&e.length>je.length){let r=e.slice(0,-je.length);return[r,`${r}${Kn}`]}return t.endsWith(Kn)&&e.length>Kn.length?[`${e.slice(0,-Kn.length)}${je}`,`${e}${je}`]:[`${e}${je}`]}function ci(n,e,t,r){let i=n.trim().toLowerCase(),o=e.trim().toLowerCase();if(i.length===0||o.length===0)return!1;if(i===o)return!0;let s=t?.trim().toLowerCase(),a=r?.trim().toLowerCase();return s===o||a===i||s&&s===a?!0:dt(n).some(l=>l.toLowerCase()===o)||dt(e).some(l=>l.toLowerCase()===i)}function di(n,e){let t=e??pd(n,void 0),r=[],i=new Set;for(let o of[!0,!1])for(let s=n.length-1;s>=0;s--){let a=n[s];if(oe(a)||a.layerRole===at||!R(a.metadata)||a.metadata[tt]!==jr)continue;let l=Ge(a,t);if(l!==o)continue;let c=Os(a.metadata[ye]),d=I(a.metadata[Ae]);if(c===void 0||d===void 0)continue;let u=`${a.source??a.name}\0${d.toLowerCase()}`;if(i.has(u))continue;i.add(u);let p=I(a.metadata[st]),f=js(a.metadata[Dt])?.map((g,m)=>{if(g.color!==void 0)return g;let b=de(a.visParams?.palette?.[g.index??m]);return b===void 0?g:{...g,color:b}});r.push({source:a.source??a.name,layerName:a.name,visible:l,task:c,targetColumn:d,...p===void 0?{}:{companionColumn:p},...a.visParams===void 0?{}:{visParams:a.visParams},...f===void 0?{}:{classes:f}})}return r}function Vs(n,e,t,r=!0){let i=n.trim().toLowerCase();if(i.length===0)return;let o;for(let s of e)if(r&&s.task===he?ci(n,s.targetColumn,t,s.companionColumn):i===s.targetColumn.trim().toLowerCase()){if(s.visible)return s;o??=s}return o}var bs=new WeakMap,vs=new WeakMap,Ss=new WeakMap;function Ks(n){if(n===void 0)return"";let e=bs.get(n);return e===void 0&&(e=[n.min??"",n.max??"",n.explicitMin===!0?"1":"0",n.explicitMax===!0?"1":"0",n.palette?n.palette.join(""):"",n.saturationModulated===!0?"1":"0",n.confidenceMin??"",n.paintedFeatureCollection===!0?"1":"0",n.split??"",n.count??"",n.strokeColor??"",n.fillColor??""].join(""),bs.set(n,e)),e}function Bs(n){if(n===void 0)return"";let e=[];for(let t of n)e.push([`${typeof t.code}:${t.code}`,t.name,t.count??"",t.color??"",t.index??""].join(""));return e.join("")}function zs(n){if(n===void 0)return"";let e=vs.get(n);return e===void 0&&(e=[n.task,n.targetColumn,n.companionColumn??"",Ks(n.visParams),Bs(n.classes)].join(""),vs.set(n,e)),e}function ui(n){return n===void 0?"":[n.task,n.targetColumn,n.companionColumn??"",Ks(n.visParams),Bs(n.classes)].join("")}function $t(n){return n.length===0?"":n.map(e=>`${e.visible?"1":"0"}${ui(e)}`).join("")}function un(n,e=1/0){let t=Math.min(n.length,e);if(t<=0)return[];let r=e>=n.length;if(r){let s=Ss.get(n);if(s!==void 0)return s}let i=[],o=new Set;for(let s=0;s<t;s++)for(let a of Object.keys(n[s]))o.has(a)||(o.add(a),i.push(a));return r&&Ss.set(n,i),i}function pi(n){let e=I(n);return e!==void 0&&!Xn(e)}function ht(n){let e=n.clusterIds!==void 0||n.hasClusterIds===!0;return n.colorBy??(e?G:Y)}function Hs(n){let e=un(n).filter(pi);return e.length>0?e:void 0}function Ed(n,e,t){let r=new Set,i=c=>{c!==void 0&&!Xn(c)&&r.add(c)};if(n.metadataColumns!==void 0)for(let c of n.metadataColumns)i(c);else if(e!==void 0)for(let c of un(e.metadata))i(c);if(e?.columnSpecs!==void 0)for(let c of Object.keys(e.columnSpecs))i(c);if(i(n.colorBy),r.size===0)return;let o=new Map;for(let c of r){let d=c.toLowerCase();o.has(d)||o.set(d,c)}if(t.task!==he)return o.get(t.targetColumn.trim().toLowerCase());let s=[],a=new Set,l=c=>{if(c===void 0)return;let d=c.toLowerCase();a.has(d)||(a.add(d),s.push(c))};if(t.targetColumn.toLowerCase().endsWith(je))l(t.targetColumn),l(t.companionColumn);else{t.companionColumn&&t.companionColumn.toLowerCase().endsWith(je)&&l(t.companionColumn);for(let c of dt(t.targetColumn))c.toLowerCase().endsWith(je)&&l(c);l(t.targetColumn),l(t.companionColumn)}for(let c of dt(t.targetColumn))l(c);for(let c of s){let d=o.get(c.toLowerCase());if(d!==void 0)return d}}function hi(n,e,t){if(n.colorByExplicit===!0)return n.colorBy;let r=n.defaultColorBy??n.colorBy,i=n.colorBy===void 0&&r===Y?void 0:r;if(!e.some(o=>o.visible))return i;for(let o of e){if(!o.visible)continue;let s=Ed(n,t,o);if(s!==void 0)return s}return i}function fi(n){let e=ct(n[ds],Ls)?n[ds]:void 0,t=typeof n[Xr]=="number"&&Number.isFinite(n[Xr])?n[Xr]:void 0,r=ct(n[us],Pc)?n[us]:void 0,i=typeof n[Wr]=="number"&&Number.isFinite(n[Wr])?n[Wr]:void 0,o=ld(n[rt]),s=cd(n[kn]),a=dd(n[An]),l=typeof n[ps]=="boolean"?n[ps]:void 0,c=gs(n[Dc]),d=gs(n[Oc]),u=vd(n[_t]);return{center:e,zoom:t,bounds:r,viewRevision:i,layers:o,projections:u,...s===void 0?{}:{layerStates:s},...a===void 0?{}:{groupStates:a},...l===void 0?{}:{showLabels:l},...c===void 0?{}:{aoi:c},...d===void 0?{}:{drawnAoi:d}}}function Gs(n){if(!n)return null;try{let e=JSON.parse(n);return!R(e)||!R(e.error)?null:I(e.error.message)??null}catch{return null}}var Wn=tn-1,xd=5,Cd=6,wd=5,Pd=12,Td=4,Id=1e-12,Us=6371.0088,yi=Math.PI/180,Ys=1e-5,Md=["nw","n","ne","e","se","s","sw","w"],bi={nw:{lonAxis:"west",latAxis:"north"},n:{lonAxis:"mid",latAxis:"north"},ne:{lonAxis:"east",latAxis:"north"},e:{lonAxis:"east",latAxis:"mid"},se:{lonAxis:"east",latAxis:"south"},s:{lonAxis:"mid",latAxis:"south"},sw:{lonAxis:"west",latAxis:"south"},w:{lonAxis:"west",latAxis:"mid"}};function Xs(n){if(n.length<Wn)throw new Error(`Polygon requires at least ${Wn} vertices, got ${n.length}.`);let e=ea(gi(n));if(!mi(e))throw new Error("Polygon requires at least 3 distinct non-collinear vertices.");return{type:"Polygon",coordinates:[ta(e)]}}function Ws(n){if(n.length<tn)return 0;let e=n.length-1,t=0;for(let r=0;r<e;r++){let[i,o]=n[r],[s,a]=n[(r+1)%e],l=(s-i)*yi,c=Math.sin(o*yi),d=Math.sin(a*yi);t+=l*(2+c+d)}return Math.abs(t)*Us*Us/2}function qs(n){if(n.length===0)return 0;let e=Ws(n[0]);for(let t=1;t<n.length;t++)e-=Ws(n[t]);return Math.max(0,e)}function vi(n){let e=ve(n);if(e.type==="Polygon")return qs(e.coordinates);let t=0;for(let r of e.coordinates)t+=qs(r);return t}function Si(n){return!Number.isFinite(n)||n<=0?"0":n>=100?Math.round(n).toLocaleString("en-US"):n>=1?n.toLocaleString("en-US",{minimumFractionDigits:1,maximumFractionDigits:1}):n.toLocaleString("en-US",{minimumFractionDigits:2,maximumFractionDigits:2})}function gi(n,e){if(n.length===0)return[];let r=[[e===void 0?n[0][0]:W(n[0][0],e),q(n[0][1])]];for(let i=1;i<n.length;i++){let o=r[i-1][0];r.push([W(n[i][0],o),q(n[i][1])])}return r}function ea(n){let e=1/0,t=-1/0;for(let[o]of n)o<e&&(e=o),o>t&&(t=o);let r=(e+t)/2,i=Math.round((Ce(r)-r)/ae)*ae;return n.map(([o,s])=>[i===0?o:o+i,q(s)])}function ta(n){let e=[];for(let t=0;t<n.length;t++){let r=n[t],i=n[(t+1)%n.length];e.push([Ce(r[0]),q(r[1])]);let o=i[0]-r[0];if(Math.abs(o)>=pe){let s=Math.floor(Math.abs(o)/pe)+1;for(let a=1;a<s;a++){let l=a/s;e.push([Ce(r[0]+o*l),q(r[1]+(i[1]-r[1])*l)])}}}return e.push(e[0]),e}function mi(n){if(n.length<Wn)return!1;let e=0;for(let t=0;t<n.length;t++){let[r,i]=n[t],[o,s]=n[(t+1)%n.length];e+=r*s-o*i}return Math.abs(e)>Id}function Li(n,e){let t=ea([n,e]),r=Math.min(t[0][0],t[1][0]),i=Math.max(t[0][0],t[1][0]),o=Math.min(t[0][1],t[1][1]),s=Math.max(t[0][1],t[1][1]);return r===i||o===s||i-r>=ae?null:{type:"Polygon",coordinates:[ta([[r,o],[i,o],[i,s],[r,s]])]}}function Js(n,e){return Li(n,[W(e[0],n[0]),e[1]])}function Rd(n){if(n.length<=5)return[...n];let e=n.slice(0,-1),t=e.filter((r,i)=>{let o=e[(i-1+e.length)%e.length],s=e[(i+1)%e.length];return!(o[1]===r[1]&&r[1]===s[1]&&(o[0]<r[0]&&r[0]<s[0]||o[0]>r[0]&&r[0]>s[0]))});return t.length>0?[...t,t[0]]:[]}function _d(n,e){if(!n||n.type!=="Polygon"||n.coordinates.length!==1)return null;let t=ve(n,e);if(t.type!=="Polygon")return null;let r=Rd(t.coordinates[0]);if(r.length!==5)return null;let[i,o,s,a,l]=r;return i[0]!==l[0]||i[1]!==l[1]||i[1]!==o[1]||s[1]!==a[1]||i[0]!==a[0]||o[0]!==s[0]||!(i[0]<o[0]&&i[1]<s[1])?null:[i[0],i[1],o[0],s[1]]}function Zs(n,e){let[t,r,i,o]=n,{lonAxis:s,latAxis:a}=bi[e],l=s==="west"?t:s==="east"?i:(t+i)/2;return[a==="south"?r:a==="north"?o:(r+o)/2,l]}function kd(n,e,t){let[r,i,o,s]=n,[a,l]=t,{lonAxis:c,latAxis:d}=bi[e],[u,p]=c==="west"?[o,a]:c==="east"?[r,a]:[r,o],[h,f]=d==="north"?[i,l]:d==="south"?[s,l]:[i,s];return Li([u,h],[p,f])}function Qs(n){return n.containerPoint?n.containerPoint:n.originalEvent?{x:n.originalEvent.clientX,y:n.originalEvent.clientY}:null}var qn=class{constructor(e,t,r,i,o){this.leaflet=e;this.map=t;this.onChange=r;this.onClearSelection=i;this.onCancelPendingClear=o;this.root=document.createElement("div"),this.root.className="aoi-toolbar",this.root.setAttribute("role","toolbar"),this.root.setAttribute("aria-label","Area of interest drawing controls"),e.DomEvent.disableClickPropagation(this.root),e.DomEvent.disableScrollPropagation(this.root),this.control=e.control({position:"topright"}),this.control.onAdd=()=>this.root,this.control.addTo(t);let s=this.handleMapMouseDown.bind(this),a=this.handleMapMouseMove.bind(this),l=this.handleMapMouseUp.bind(this),c=this.handleMapDblClick.bind(this),d=this.handleWindowMouseUp.bind(this),u=this.handleWindowKeyDown.bind(this);this.map.on("mousedown",s),this.map.on("mousemove",a),this.map.on("mouseup",l),this.map.on("dblclick",c),window.addEventListener("mouseup",d),window.addEventListener("keydown",u),this.detachListeners=()=>{this.map.off?.("mousedown",s),this.map.off?.("mousemove",a),this.map.off?.("mouseup",l),this.map.off?.("dblclick",c),window.removeEventListener("mouseup",d),window.removeEventListener("keydown",u)},this.render()}leaflet;map;onChange;onClearSelection;onCancelPendingClear;control;root;detachListeners;resizeHandlesByDir=new Map;mode="idle";drawnAoi=null;drawnAoiLayer=null;lastDrawnAoiKey="";vertices=[];rectDrag=null;cursorLatLng=null;draftLayer=null;draftVertexMarkers=[];committedRectBounds=null;resizeDrag=null;suppressClickTimer=null;hasExternalSelection=!1;externalSelectionSummary=null;setSelectionState(e){this.hasExternalSelection===e.hasSelection&&this.externalSelectionSummary===e.summary||(this.hasExternalSelection=e.hasSelection,this.externalSelectionSummary=e.summary,this.render())}clearDrawnAoi(){this.drawnAoi!==null&&(this.mode!=="idle"&&this.setMode("idle"),this.handleClear())}setDrawnAoi(e){let t=this.resizeDrag;if(t!==null){this.resizeDrag={...t,pendingExternal:{aoi:e??null}};return}let r=e??null;this.drawnAoi=r,this.renderDisplayedAoi(r),this.render()}handleMapClick(e,t){if(this.suppressClickTimer!==null)return this.clearSuppressClick(),!0;let r=(t?.detail??1)>1;if(this.mode==="idle")return r;if(r&&this.mode==="polygon"&&this.canFinishPolygon())return!0;let i=[e.lng,q(e.lat)];if(this.mode==="rectangle"){if(this.rectDrag=null,this.vertices.length===0)return this.vertices.push(i),this.updateDraftLayer(),this.render(),!0;let a=Js(this.vertices[0],i);return a!==null&&this.commitAoi(a),!0}let o=this.vertices[0];if(o&&this.canFinishPolygon()){let a=W(i[0],o[0]);if(Math.abs(a-o[0])<=Ys&&Math.abs(i[1]-o[1])<=Ys)return this.finishPolygon(),!0}let s=this.vertices[this.vertices.length-1];if(s){let a=W(i[0],s[0]);if(a===s[0]&&i[1]===s[1])return!0;this.vertices.push([a,i[1]])}else this.vertices.push(i);return this.updateDraftLayer(),this.render(),!0}handleMapDblClick(e){this.onCancelPendingClear?.(),!(this.mode!=="polygon"||!this.canFinishPolygon())&&(e.originalEvent?.preventDefault?.(),this.suppressPostDragClick(),this.finishPolygon())}destroy(){this.clearSuppressClick(),this.detachListeners(),this.drawnAoi=null,this.renderDisplayedAoi(null),this.setMode("idle"),this.control.remove()}getReferenceLon(){return this.map.getCenter?.().lng}renderDisplayedAoi(e){let t=this.getReferenceLon(),r=e!==null?ve(e,t):null,i=r!==null?JSON.stringify(r):"";i!==this.lastDrawnAoiKey&&(this.drawnAoiLayer!==null&&(this.map.removeLayer(this.drawnAoiLayer),this.drawnAoiLayer=null),this.lastDrawnAoiKey="",r!==null&&(this.drawnAoiLayer=this.leaflet.geoJSON(r,{interactive:!1,style:{className:"drawn-aoi-overlay"}}).addTo(this.map),this.lastDrawnAoiKey=i)),this.committedRectBounds=_d(e,t),this.syncResizeHandles()}handleMapMouseDown(e){(e.originalEvent?.detail??1)>1&&this.onCancelPendingClear?.(),!(this.mode!=="rectangle"||this.vertices.length>0)&&(e.originalEvent?.preventDefault?.(),this.rectDrag={anchor:[e.latlng.lng,q(e.latlng.lat)],startPoint:Qs(e),dragging:!1})}handleMapMouseMove(e){let{latlng:t}=e,r=this.resizeDrag;if(r!==null){let o=W(t.lng,r.lastCursorLon),s=kd(r.startBounds,r.dir,[o,q(t.lat)]);this.resizeDrag={...r,lastCursorLon:o,resizedPolygon:s??r.resizedPolygon},s!==null&&this.renderDisplayedAoi(s);return}let i=this.rectDrag;if(this.mode==="rectangle"&&i!==null){if(!i.dragging){let o=Qs(e);if(i.startPoint&&o){if(Math.hypot(o.x-i.startPoint.x,o.y-i.startPoint.y)<Td)return}else if(t.lng===i.anchor[0]&&q(t.lat)===i.anchor[1])return;this.rectDrag={...i,dragging:!0},this.render()}this.cursorLatLng=t,this.updateDraftLayer();return}this.mode==="idle"||this.vertices.length===0||(this.cursorLatLng=t,this.updateDraftLayer())}handleMapMouseUp(e){if(this.resizeDrag!==null){this.finishResizeDrag();return}let t=this.rectDrag;if(this.mode==="rectangle"&&t!==null){if(this.rectDrag=null,!t.dragging)return;let r=Js(t.anchor,[e.latlng.lng,q(e.latlng.lat)]);r!==null?(this.suppressPostDragClick(),this.commitAoi(r)):(this.updateDraftLayer(),this.render())}}handleWindowMouseUp(){this.finishResizeDrag(),this.rectDrag!==null&&(this.rectDrag=null,this.updateDraftLayer(),this.render())}handleWindowKeyDown(e){if(e.key==="Enter"&&this.mode==="polygon"){this.canFinishPolygon()&&(e.preventDefault(),this.finishPolygon());return}e.key==="Escape"&&(this.resizeDrag!==null?this.cancelResizeDrag():this.mode!=="idle"&&this.setMode("idle"))}startResizeDrag(e){let t=this.committedRectBounds;this.mode!=="idle"||t===null||(this.onCancelPendingClear?.(),this.resizeDrag={dir:e,startBounds:t,lastCursorLon:Zs(t,e)[1],resizedPolygon:null,pendingExternal:null},this.map.dragging?.disable(),this.syncMapContainerClasses())}resetResizeDrag(){let e=this.resizeDrag;return e===null?null:(this.resizeDrag=null,this.map.dragging?.enable(),this.syncMapContainerClasses(),e)}finishResizeDrag(){let e=this.resetResizeDrag();e!==null&&(this.suppressPostDragClick(),e.resizedPolygon!==null?(this.drawnAoi=e.resizedPolygon,this.render(),this.onChange(e.resizedPolygon)):e.pendingExternal!==null&&this.setDrawnAoi(e.pendingExternal.aoi))}cancelResizeDrag(){let e=this.resetResizeDrag();if(e!==null){if(e.pendingExternal!==null){this.setDrawnAoi(e.pendingExternal.aoi);return}this.renderDisplayedAoi(this.drawnAoi)}}suppressPostDragClick(){this.clearSuppressClick(),this.suppressClickTimer=setTimeout(()=>{this.suppressClickTimer=null},0)}clearSuppressClick(){this.suppressClickTimer!==null&&(clearTimeout(this.suppressClickTimer),this.suppressClickTimer=null)}setMode(e){this.onCancelPendingClear?.(),this.resetResizeDrag(),e!=="idle"&&this.clearSuppressClick();let t=this.mode;this.mode=e,this.vertices=[],this.rectDrag=null,this.cursorLatLng=null,this.clearDraftOverlays(),e==="rectangle"?this.map.dragging?.disable():t==="rectangle"&&this.map.dragging?.enable(),e!=="idle"?this.map.doubleClickZoom?.disable():t!=="idle"&&this.map.doubleClickZoom?.enable(),this.syncMapContainerClasses(),this.syncResizeHandles(),this.render()}canFinishPolygon(){return this.mode==="polygon"&&this.vertices.length>=Wn&&mi(gi(this.vertices))}focusActionButton(e){this.root.querySelector(`button[data-action="${e}"]`)?.focus()}commitAoi(e){this.drawnAoi=e,this.renderDisplayedAoi(e),this.setMode("idle"),this.onChange(e)}finishPolygon(){if(!this.canFinishPolygon())return;let e=this.root.contains(document.activeElement);this.commitAoi(Xs(this.vertices)),e&&this.focusActionButton("pointer")}handleClear(){if(this.mode!=="idle"&&this.setMode("idle"),this.drawnAoi===null&&!this.hasExternalSelection)return;let e=this.root.contains(document.activeElement),t=this.drawnAoi!==null;t&&(this.drawnAoi=null,this.renderDisplayedAoi(null),this.render()),e&&this.focusActionButton("pointer"),t?this.onChange(null):this.onClearSelection?.()}updateDraftLayer(){this.clearDraftOverlays();let e=this.getReferenceLon();if(this.mode==="rectangle"){let r=this.vertices[0]??(this.rectDrag?.dragging?this.rectDrag.anchor:null);if(!r)return;let i=[e===void 0?r[0]:W(r[0],e),r[1]];if(this.addDraftVertexMarker(i),this.cursorLatLng){let o=[W(this.cursorLatLng.lng,i[0]),q(this.cursorLatLng.lat)],s=Li(i,o);s&&(this.renderDraftGeoJson(ve(s,e)),this.addDraftVertexMarker(o))}return}if(this.vertices.length===0)return;let t=gi(this.vertices,e);for(let r=0;r<t.length;r++)this.addDraftVertexMarker(t[r],r===0&&this.canFinishPolygon());if(this.cursorLatLng){let r=t[t.length-1],i=W(this.cursorLatLng.lng,r[0]),o=q(this.cursorLatLng.lat);(i!==r[0]||o!==r[1])&&t.push([i,o])}mi(t)?this.renderDraftGeoJson(ve(Xs(t),e)):t.length>=2&&this.renderDraftGeoJson({type:"LineString",coordinates:t})}renderDraftGeoJson(e){this.draftLayer=this.leaflet.geoJSON(e,{interactive:!1,style:{className:"aoi-draft-overlay"}}).addTo(this.map)}addDraftVertexMarker([e,t],r=!1){let i=this.leaflet.circleMarker([t,e],{className:"aoi-vertex-marker",radius:xd,interactive:r,bubblingMouseEvents:!1}).addTo(this.map);r&&i.on("click",()=>{this.suppressPostDragClick(),this.finishPolygon()}),this.draftVertexMarkers.push(i)}clearDraftOverlays(){this.draftLayer&&(this.map.removeLayer(this.draftLayer),this.draftLayer=null);for(let e of this.draftVertexMarkers)this.map.removeLayer(e);this.draftVertexMarkers=[]}syncResizeHandles(){let e=this.mode==="idle"?this.committedRectBounds:null;if(!e){this.clearResizeHandles();return}for(let t of Md){let r=Zs(e,t),i=this.resizeHandlesByDir.get(t);if(i?.dot.setLatLng&&i.hit.setLatLng){i.dot.setLatLng(r),i.hit.setLatLng(r);continue}i&&(this.map.removeLayer(i.dot),this.map.removeLayer(i.hit));let o=bi[t],s=o.lonAxis!=="mid"&&o.latAxis!=="mid",a=this.leaflet.circleMarker(r,{className:"aoi-resize-handle-dot",radius:s?Cd:wd,interactive:!1}).addTo(this.map),l=this.leaflet.circleMarker(r,{className:`aoi-resize-handle aoi-resize-handle-${t}`,radius:Pd,interactive:!0,bubblingMouseEvents:!1}).on("mousedown",()=>{this.startResizeDrag(t)}).addTo(this.map);this.resizeHandlesByDir.set(t,{dot:a,hit:l})}}clearResizeHandles(){for(let{dot:e,hit:t}of this.resizeHandlesByDir.values())this.map.removeLayer(e),this.map.removeLayer(t);this.resizeHandlesByDir.clear()}syncMapContainerClasses(){let e=this.root.closest(".leaflet-container, .viewer-host");e&&(e.classList.toggle("aoi-drawing",this.mode!=="idle"),e.classList.toggle("aoi-resizing",this.resizeDrag!==null))}computeSelectionSummary(){let e=this.drawnAoi!==null?vi(this.drawnAoi):0,t=e>0?`${Si(e)} km\xB2`:"";return this.externalSelectionSummary?t&&!this.externalSelectionSummary.includes("km\xB2")?`${this.externalSelectionSummary} \xB7 ${t}`:this.externalSelectionSummary:this.drawnAoi!==null?t?`Selected region \xB7 ${t}`:"Selected region":""}render(){let e=this.mode==="idle",t=this.mode==="rectangle",r=this.mode==="polygon",i=this.mode==="idle"&&(this.drawnAoi!==null||this.hasExternalSelection),o=i?this.computeSelectionSummary():"";K(y`
        <div class="aoi-mode-group">
          <button
            type="button"
            class="aoi-draw-btn"
            data-action="pointer"
            aria-pressed=${e?"true":"false"}
            @click=${()=>{this.setMode("idle")}}
          >
            <agys-icon name="near_me"></agys-icon>
            <span>Pointer</span>
          </button>
          <button
            type="button"
            class="aoi-draw-btn"
            data-action="rectangle"
            aria-pressed=${t?"true":"false"}
            @click=${()=>{this.setMode(this.mode==="rectangle"?"idle":"rectangle")}}
          >
            <agys-icon name="crop_square"></agys-icon>
            <span>Box</span>
          </button>
          <button
            type="button"
            class="aoi-draw-btn"
            data-action="polygon"
            aria-pressed=${r?"true":"false"}
            @click=${()=>{this.setMode(this.mode==="polygon"?"idle":"polygon")}}
          >
            <agys-icon name="pentagon"></agys-icon>
            <span>Polygon</span>
          </button>
        </div>
        <span
          class="aoi-selection-divider"
          aria-hidden="true"
          ?hidden=${!i}
        ></span>
        <div class="aoi-selection-group" ?data-empty=${!i}>
          <div class="aoi-selection-status" role="status" aria-live="polite">
            <span
              class="aoi-selection-text"
              title=${o||E}
            >${o}</span>
          </div>
          <button
            type="button"
            class="aoi-draw-btn aoi-clear-btn"
            data-action="clear"
            aria-label="Clear selection"
            ?hidden=${!i}
            @click=${()=>{this.handleClear()}}
          >
            <agys-icon name="close"></agys-icon>
            <span>Clear</span>
          </button>
        </div>
      `,this.root)}};import{customElement as Ad,property as be}from"lit/decorators";import{classMap as Dd}from"lit/directives/class-map.js";function Jn(n,e){for(let t of n.getAttributeNames())(t==="title"||t.startsWith("aria-"))&&console.warn(`<${n.localName}> ignores ${t}; ${e}`)}var U=class extends V{constructor(){super();this.variant="secondary";this.disabled=!1;this.leadingIcon="";this.trailingIcon="";this.label="";this.tooltip="";this.iconOnly=!1;this.controls=[];this.describedBy=[];this.addEventListener("click",t=>{this.disabled&&t.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Jn(this,"use label, tooltip, pressed, expanded, haspopup, controls or describedBy.")}updated(t){(t.has("iconOnly")||t.has("label"))&&this.iconOnly&&!this.label&&console.warn("<agys-button icon-only> needs a label.",this);let r=this.renderRoot.querySelector("button");r&&(t.has("controls")&&"ariaControlsElements"in r&&(r.ariaControlsElements=na(this.controls)),t.has("describedBy")&&"ariaDescribedByElements"in r&&(r.ariaDescribedByElements=na(this.describedBy)))}get buttonClasses(){return Dd({"has-leading-icon":!!this.leadingIcon,"has-trailing-icon":!!this.trailingIcon,"icon-only":this.iconOnly})}render(){return y`<button
      type="button"
      class=${this.buttonClasses}
      ?disabled=${this.disabled}
      aria-label=${this.label||E}
      title=${this.tooltip||E}
      aria-pressed=${ra(this.pressed)}
      aria-expanded=${ra(this.expanded)}
      aria-haspopup=${this.haspopup??E}
    >${this.renderIcon(this.leadingIcon)}${this.iconOnly?E:y`<slot></slot>${this.renderIcon(this.trailingIcon)}`}</button>`}renderIcon(t){return t?y`<agys-icon name=${t}></agys-icon>`:E}};U.shadowRootOptions={...V.shadowRootOptions,delegatesFocus:!0},U.styles=z`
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
  `,x([be({type:String,reflect:!0})],U.prototype,"variant",2),x([be({type:String,reflect:!0})],U.prototype,"size",2),x([be({type:Boolean,reflect:!0})],U.prototype,"disabled",2),x([be({type:String,attribute:"leading-icon"})],U.prototype,"leadingIcon",2),x([be({type:String,attribute:"trailing-icon"})],U.prototype,"trailingIcon",2),x([be({type:String})],U.prototype,"label",2),x([be({type:String})],U.prototype,"tooltip",2),x([be({type:Boolean,reflect:!0,attribute:"icon-only"})],U.prototype,"iconOnly",2),x([be({type:Boolean,reflect:!0})],U.prototype,"pressed",2),x([be({type:Boolean})],U.prototype,"expanded",2),x([be({type:String})],U.prototype,"haspopup",2),x([be({attribute:!1})],U.prototype,"controls",2),x([be({attribute:!1})],U.prototype,"describedBy",2),U=x([Ad("agys-button")],U);function na(n){return n.length?[...n]:null}function ra(n){return n===void 0?E:n?"true":"false"}var ia="Map labels",Zn=class{constructor(e,t,r){this.callbacks=r;this.root=document.createElement("div"),this.root.className="basemap-control",this.root.setAttribute("role","group"),this.root.setAttribute("aria-label","Basemap"),e.DomEvent.disableClickPropagation(this.root),e.DomEvent.disableScrollPropagation(this.root),this.control=e.control({position:"topright"}),this.control.onAdd=()=>this.root,this.control.addTo(t),this.renderControl()}callbacks;root;control;state={showLabels:!1};update(e){e.showLabels!==this.state.showLabels&&(this.state=e,this.renderControl())}destroy(){this.control.remove()}renderControl(){let{showLabels:e}=this.state;K(y`
        <agys-button
          class="basemap-control-labels"
          variant="ghost"
          icon-only
          leading-icon=${e?"label":"label_off"}
          label=${ia}
          tooltip=${ia}
          .pressed=${e}
          @click=${()=>{this.callbacks.onLabelsChange(!this.state.showLabels)}}
        ></agys-button>
      `,this.root)}};import{live as tu}from"lit/directives/live.js";var Od="ProjectionError",jd=1;var Nd="tile_url",aa="n_samples",Ye="all_coordinates",la="explained_variance_ratio",Ei="cluster_ids",oa="trajectories",ft="all_trajectories",$d="trajectory_id",Fd="points",Vd="timestamps",Kd="indices",A=class extends Error{constructor(e,t){super(`Projection "${e}": ${t}`),this.name=Od}};function se(n,e=""){return JSON.stringify([e,n.source,n.revision??0])}function pn(n){return n.geoLocatedCount>0}function Ft(n,e){return n.order!==e.order?e.order-n.order:n.source<e.source?-1:n.source>e.source?1:0}function ca(n){let e=[];for(let t of Object.keys(n)){let r=j(n,t);r!==void 0&&e.push(r)}return e.sort(Ft)}function we(n){let e=null;for(let t of Object.keys(n)){let r=j(n,t);r===void 0||r.visible===!1||(e===null||Ft(r,e)<0)&&(e=r)}return e}function xi(n,e,t){let r=j(n,e);if(r===void 0)return null;if(t){let o=[{source:e,visible:!0}];for(let s of Object.keys(n)){let a=j(n,s);a!==void 0&&a.source!==e&&a.visible!==!1&&o.push({source:a.source,visible:!1})}return r.visible!==!1&&o.length===1?null:o}if(r.visible===!1)return null;let i=[];for(let o of Object.keys(n)){let s=j(n,o);s!==void 0&&s.visible!==!1&&i.push({source:s.source,visible:!1})}return i}function da(n,e){let t=e.trim();if(!t)throw new A(e,"source path must be a non-empty string.");if(!R(n))throw new A(t,"must be a JSON object.");if(n[nt]!==Tn)throw n[nt]===void 0&&(typeof n[Nd]=="string"||Array.isArray(n[rt]))?new A(t,`is a layer manifest ('${nt}' must be '${Tn}'); use load_manifest instead of load_projection.`):new A(t,`'${nt}' must be '${Tn}'.`);let r=Ci(n[Qt],Qt,t),i=si(n[He]);if(i===void 0)throw new A(t,`'${He}' must be '${H}', '${Ie}', '${Oe}', or '${le}'.`);let o=i===le?H:i,s=ai(n[ot]);if(s===void 0)throw new A(t,`'${ot}' must be 2 or 3.`);let a=zd(n[Rt],s,t),l=Hd(n[aa],t),c=ua(n[Zt],Zt,l,s,t),d=Gd(n[Ye],l,s,t);if(i===le){if(d===void 0||d.pca===void 0)throw new A(t,`'${Ye}' must include '${H}' when '${He}' is '${le}'.`)}else if(d!==void 0)throw new A(t,`'${Ye}' is only supported when '${He}' is '${le}'.`);let u=Ud(n[it],l,t),p=u.map(T=>As(T)),{geoLocatedCount:h,bounds:f}=Yd(p),g=Bd(n[Br],Br,t),m=n[zr];if(m!==void 0&&typeof m!="boolean")throw new A(t,`'${zr}' must be a boolean.`);let b=Xd(n[la],s,t),w=Wd(n[Ei],l,t),P=g??(w!==void 0?G:void 0),M=n[Hr],C=M===void 0?void 0:$s(M);if(C===void 0&&M!==void 0&&(!R(M)||Object.keys(M).length>0))throw new A(t,`'${Hr}' must map column names to valid target color specifications.`);let L=C??Fs(n,P),_=Zd(n[oa],oa,l,s,t),S=Qd(n[ft],l,s,t);if(S!==void 0){if(i!==le||d===void 0)throw new A(t,`'${ft}' is only supported when '${He}' is '${le}'.`);for(let T of Object.keys(S))if(d[T]===void 0)throw new A(t,`'${ft}.${T}' has no matching '${Ye}.${T}' entry.`)}let v=eu(n[en],t),k=Fn.filter(T=>T===o||d?.[T]!==void 0),O=Hs(u),N={source:t,order:jd,visible:!0,title:r,method:i,activeMethod:o,dimensions:s,axes:a,nSamples:l,availableMethods:k,geoLocatedCount:h,...P===void 0?{}:{colorBy:P},...m===void 0?{}:{colorByExplicit:m},...O===void 0?{}:{metadataColumns:O},...w===void 0?{}:{hasClusterIds:!0},...b===void 0?{}:{explainedVarianceRatio:b},...v===void 0?{}:{diagnostics:v}},J={...N,...L===void 0?{}:{columnSpecs:L},coordinates:c,...d===void 0?{}:{allCoordinates:d},metadata:u,geoPositions:p,...w===void 0?{}:{clusterIds:w},..._===void 0?{}:{trajectories:_},...S===void 0?{}:{allTrajectories:S}};return{projection:N,dataset:J,...f===void 0?{}:{bounds:f}}}function Ci(n,e,t){let r=I(n);if(r===void 0)throw new A(t,`'${e}' must be a non-empty string.`);return r}function Bd(n,e,t){if(n!==void 0)return Ci(n,e,t)}function zd(n,e,t){if(!Array.isArray(n)||n.length!==e)throw new A(t,`'${Rt}' must be an array of ${e} non-empty strings.`);return n.map((r,i)=>Ci(r,`${Rt}[${i}]`,t))}function Hd(n,e){if(typeof n!="number"||!Number.isInteger(n)||n<rn)throw new A(e,`'${aa}' must be an integer >= ${rn}.`);return n}function ua(n,e,t,r,i){if(!Array.isArray(n)||n.length!==t||!n.every(o=>ct(o,r)))throw new A(i,`'${e}' must be an array of ${t} finite ${r}D coordinate tuples.`);return n}function Gd(n,e,t,r){if(n===void 0)return;if(!R(n))throw new A(r,`'${Ye}' must be a non-empty object keyed by projection method.`);let i=Object.entries(n);if(i.length===0)throw new A(r,`'${Ye}' must be a non-empty object keyed by projection method.`);let o={};for(let[s,a]of i){let l=jt(s);if(l===void 0)throw new A(r,`'${Ye}.${s}' is not a supported projection method ('${H}', '${Ie}', or '${Oe}').`);o[l]=ua(a,`${Ye}.${s}`,e,t,r)}return o}function sa(n){return n===null||typeof n=="string"||typeof n=="boolean"||typeof n=="number"&&Number.isFinite(n)}function Ud(n,e,t){if(!Array.isArray(n)||n.length!==e)throw new A(t,`'${it}' must be an array of ${e} objects.`);return n.map((r,i)=>{if(!R(r))throw new A(t,`'${it}[${i}]' must be an object.`);let o={};for(let[s,a]of Object.entries(r)){if(!sa(a))continue;let l=s.trim();l.length===0||ln(l)||l!==s&&sa(j(r,l))||j(o,l)===void 0&&(o[l]=a)}return o})}function Yd(n){let e=0,t=1/0,r=1/0,i=-1/0,o=-1/0;for(let s of n){if(s===null)continue;e++;let[a,l]=s;a<t&&(t=a),a>i&&(i=a),l<r&&(r=l),l>o&&(o=l)}return e===0||i-t>qt?{geoLocatedCount:e}:{geoLocatedCount:e,bounds:[t,r,i,o]}}function Xd(n,e,t){if(n===void 0)return;let r=li(n,e);if(r===void 0)throw new A(t,`'${la}' must be an array of ${e} non-negative finite numbers.`);return r}function Wd(n,e,t){if(n!==void 0){if(!Array.isArray(n)||n.length!==e)throw new A(t,`'${Ei}' must be an array of ${e} integers >= ${Vn}.`);for(let r=0;r<n.length;r++){let i=n[r];if(typeof i!="number"||!Number.isInteger(i)||i<Vn)throw new A(t,`'${Ei}[${r}]' must be an integer >= ${Vn}.`)}return n}}function qd(n){return typeof n=="number"?Number.isFinite(n)?n:void 0:I(n)}function Jd(n,e,t,r,i){if(!R(n))throw new A(i,`'${e}' must be an object.`);let o=I(n[$d]),s=n[Fd],a=n[Vd],l=n[Kd],c=`'${e}' must be a valid ${r}D trajectory with >= ${Yr} points, non-empty timestamps, and integer sample indices in [0, ${t-1}].`;if(o===void 0||!Array.isArray(s)||s.length<Yr||!s.every(u=>ct(u,r))||!Array.isArray(a)||a.length!==s.length||!Array.isArray(l)||l.length!==s.length||!l.every(u=>typeof u=="number"&&Number.isInteger(u)&&u>=0&&u<t))throw new A(i,c);let d=[];for(let u of a){let p=qd(u);if(p===void 0)throw new A(i,c);d.push(p)}return{trajectoryId:o,points:s,timestamps:d,indices:l}}function pa(n,e,t,r,i){if(!Array.isArray(n))throw new A(i,`'${e}' must be an array.`);return n.map((o,s)=>Jd(o,`${e}[${s}]`,t,r,i))}function Zd(n,e,t,r,i){if(n!==void 0)return pa(n,e,t,r,i)}function Qd(n,e,t,r){if(n===void 0)return;if(!R(n))throw new A(r,`'${ft}' must be a non-empty object keyed by projection method.`);let i=Object.entries(n);if(i.length===0)throw new A(r,`'${ft}' must be a non-empty object keyed by projection method.`);let o={};for(let[s,a]of i){let l=jt(s);if(l===void 0)throw new A(r,`'${ft}.${s}' is not a supported projection method ('${H}', '${Ie}', or '${Oe}').`);o[l]=pa(a,`${ft}.${s}`,e,t,r)}return o}function eu(n,e){if(n!==void 0){if(!R(n))throw new A(e,`'${en}' must be an object.`);return n}}var Vt="projection",Qn="tile";function ya(n,e){let t=ht(n);return e.some(r=>r.value===t)?t:""}function ga(n,e){let t=[];for(let r of n)pi(r)&&t.push({value:r,label:r});return e&&t.push({value:G,label:"Unsupervised Cluster"}),t.length===0?[]:(t.push({value:"",label:"None"}),t)}function Ne(n){return`${Qn}\0${n.source??""}\0${n.name}`}function yt(n,e){if(n===e)return!0;if(!n||!e||n.length!==e.length)return!1;for(let t=0;t<n.length;t++)if(n[t]!==e[t])return!1;return!0}function er(n,e,t){for(let i of n)e.has(i)||n.delete(i);let r=!1;for(let i of t)n.has(i)||(n.add(i),r=!0);return r}function nu(n){return`${Vt}\0${n}`}function ma(n,e){let t=ca(n);if(t.length===0)return[];let r=t.find(o=>o.visible!==!1)?.source??null,i=new Map;for(let o of t)i.set(o.title,(i.get(o.title)??0)+1);return t.map(o=>{let a=(i.get(o.title)??0)>1?`${o.title} (${Ms(o.source)})`:o.title,l=e?.(o);return{kind:Vt,key:nu(o.source),source:o.source,name:a,visible:o.source===r,order:o.order,...l!==void 0&&l.options.length>0?{colorBy:l}:{}}})}function ha(n){return Math.round(n*100)}function hn(n){return n.visible&&n.opacity>0}function ru(n){let e=n.filter(t=>t.shown).length;return e===0?"none":e===n.length?"all":"mixed"}function wi(n){let e=[...n.projections??[]].sort(Ft).map(a=>({kind:Vt,row:a})),t=new Map(n.groups.map(a=>[a.key,a])),r=new Set;for(let a of n.items)a.groupKey!==void 0&&t.has(a.groupKey)&&!a.sampleOverlay&&r.add(a.groupKey);let i=new Map,o=new Set,s=[];for(let a of[...n.items].reverse()){let l={...a,percent:ha(a.opacity),shown:hn(a)},c=a.groupKey===void 0?void 0:t.get(a.groupKey);if(c===void 0){s.push({kind:"layer",row:l});continue}let d=i.get(c.key);if(d===void 0&&(d=[],i.set(c.key,d)),d.push(l),!o.has(c.key)&&(!a.sampleOverlay||!r.has(c.key))){o.add(c.key);let u=Math.max(0,Math.min(1,c.opacity??1));s.push({kind:"group",group:{...c,opacity:u,percent:ha(u),visibility:"none",children:d}})}}return{rows:[...e,...s.map(a=>a.kind==="group"?{kind:"group",group:{...a.group,visibility:a.group.opacity===0?"none":ru(a.group.children)}}:a)],layerCount:e.length+n.items.length,agentAoi:n.agentAoi}}function ba(n){return n.currentTarget.checked}function va(n){return n.currentTarget instanceof HTMLSelectElement?n.currentTarget.value:""}function fa(n){return Number(n.currentTarget.value)/100}function Pi({percent:n,ariaLabel:e,className:t,onInput:r,onChange:i}){return y`
    <input
      type="range"
      class=${t}
      min="0"
      max="100"
      step="1"
      .value=${tu(String(n))}
      aria-label=${e}
      aria-valuetext=${`${n}%`}
      @input=${o=>{r(fa(o))}}
      @change=${o=>{i(fa(o))}}
    />
  `}function Ti(n,e,t){return Pi({percent:n.percent,ariaLabel:`Opacity of ${n.name}`,className:e,onInput:r=>{t.onOpacityChange(n.name,r)},onChange:r=>{t.onOpacityCommit(n.name,r)}})}import{repeat as su}from"lit/directives/repeat.js";var Ii=[ne,nn,at];function gt(n){return Ii.includes(n)?n:void 0}function tr(n){return n.layerRole??n.name}function yn(n,e){return n.primary.layerRole!==ne?n.primary:n.rasterLayers.find(t=>t.layerRole===e)??n.primary}var iu=/^\d{4}(?:-\d{2}-\d{2})?(?:$|\.\.|\s)/;function Sa(n,e){if(n.length<2)return!1;let t=new Set;for(let r of n){let i=e(r);if(t.has(i))return!1;t.add(i)}return!0}function La(n,e){return n.every(t=>iu.test(e(t)))?[...n].sort((t,r)=>{let i=e(t),o=e(r);return i<o?-1:i>o?1:0}):n}function fn(n){let e=n.metadata;if(e===void 0)return"";let t=[I(e[ye]),I(e[$o]),I(e[Ae]),I(e[Rn]),I(e[Jt])];return t.every(r=>r===void 0)?"":JSON.stringify([...t,n.labelPrefix])}function ou(n){let e=new Map;for(let o=0;o<n.length;o++){let s=n[o];if(s.layerRole!==ne||s.epoch===void 0)continue;let a=s,l=fn(a),c=e.get(l),d=new Map(c?.byEpoch);d.set(a.epoch,a),e.set(l,{cohortKey:l,byEpoch:d,lastLayerIndex:o})}let t;for(let o of e.values())o.byEpoch.size<2||(t===void 0||o.lastLayerIndex>t.lastLayerIndex)&&(t=o);if(t===void 0)return[];let r=t.cohortKey;return[...t.byEpoch.values()].sort((o,s)=>o.epoch<s.epoch?-1:o.epoch>s.epoch?1:0).map(o=>({primary:o,rasterLayers:n.filter(s=>{if(s.layerRole===ne)return s===o;if(gt(s.layerRole)===void 0||s.epoch!==o.epoch||s.source!==o.source)return!1;let a=fn(s);return a===r||a.length===0}),sampleLayers:n.filter(s=>{if(!oe(s)||s.epoch!==o.epoch||s.source!==o.source)return!1;let a=fn(s);return a===r||a.length===0})}))}function Ea(n){let e=n.filter(s=>s.layerRole===void 0&&!oe(s)&&s.metadata?.[Mn]!==In);if(e.length<2)return[];let t=e.filter(s=>s.metadata?.[tt]===Tt),r=s=>s.epoch??s.label??s.name;if(Sa(t,r))return La(t,r);let i=e.filter(s=>s.epoch!==void 0),o=s=>s.epoch;return Sa(i,o)?La(i,o):[]}function Kt(n){if(n.length<2)return[];let e=new Map,t=[];for(let i of n){let o=i.source??"";if(o.length>0){let s=e.get(o);s!==void 0?s.push(i):e.set(o,[i])}else t.push(i)}for(let i of[...e.values()].reverse()){let o=Ea(i);if(o.length>=2)return o.map(s=>({primary:s,rasterLayers:[s],sampleLayers:[]}))}let r=ou(n);return r.length>=2?r:Ea(t).map(i=>({primary:i,rasterLayers:[i],sampleLayers:[]}))}var xa="metrics",au="classes",lu="support",cu="producers_accuracy",du="users_accuracy",uu="f1",pu="per_class",hu="confusion_matrix",Ri="held_out_test",nr="resubstitution_train",fu=5e-4,yu=[{field:"r2",label:"R\xB2",format:$e},{field:"pearson_r",label:"Pearson r",format:$e},{field:"rmse",label:"RMSE",format:Mi},{field:"mae",label:"MAE",format:Mi},{field:"mean_bias_error",label:"MBE",format:n=>Mi(n,!0)},{field:"n_evaluated",label:"n_evaluated",format:Ca}],gu=[{field:"overall_accuracy",label:"OA",format:$e},{field:"balanced_accuracy",label:"Balanced Acc",format:$e},{field:"macro_f1",label:"Macro F1",format:$e},{field:"kappa",label:"Kappa",format:$e}];function mu(n){return n===he||n===fe}function bu(n){let e=n.metadata;return e!==void 0&&mu(I(e[ye]))&&R(e[xa])}function vu(n){switch(n){case ne:return"Prediction";case nn:return"Pred + Conf";default:return"Confidence"}}function $e(n){let e=re(n);return e===void 0?"\u2014":(Math.abs(e)<fu?0:e).toFixed(3)}function Mi(n,e=!1){let t=re(n);return t===void 0?"\u2014":ut(t,e)}function Ca(n){let e=re(n);return e===void 0?"\u2014":String(Math.round(e))}function Su(n,e){let t=I(e[Jt])??I(n[Jt]),r=re(n[Fo]),i=re(n[Vo]),o=I(n[Rn]);if(t===nr){let a=r===void 0?"":` (n_train=${Math.round(r)})`;return{mode:nr,title:"In-sample resubstitution warning",detail:`Evaluated on training samples${a}; scores reflect in-sample fit and may overstate accuracy due to overfitting.`}}if(t!==Ri)return;let s=[];return r!==void 0&&s.push(`n_train=${Math.round(r)}`),i!==void 0&&s.push(`n_test=${Math.round(i)}`),o!==void 0&&s.push(`split=${o}`),{mode:Ri,title:"Held-out test validation",detail:s.length>0?s.join(" \xB7 "):"Evaluated on held-out test samples."}}function Lu(n){if(!Array.isArray(n))return[];let e=[];for(let t=0;t<n.length;t++){let r=n[t];if(!R(r))continue;let{shortCode:i,name:o}=cn(r,t);e.push({shortCode:i,name:o,prodAcc:$e(r[cu]),userAcc:$e(r[du]),f1:$e(r[uu]),support:Ca(r[lu])})}return e}function Eu(n,e,t){if(!Array.isArray(n)||n.length===0)return;let r=n.length,i=[];for(let c of n){if(!Array.isArray(c)||c.length!==r)return;let d=[];for(let u of c){let p=re(u);if(p===void 0)return;d.push(Math.round(p))}i.push(d)}let o=e.length===r,s=!o&&Array.isArray(t)&&t.length===r&&t.every(R)?t:void 0,a=Array.from({length:r},(c,d)=>{if(o){let p=e[d];return{label:p.shortCode,fullName:p.name}}if(s!==void 0){let{shortCode:p,name:h}=cn(s[d],d);return{label:p,fullName:h}}let u=String(d);return{label:u,fullName:`Class ${u}`}}),l=i.map((c,d)=>{let u=a[d];return{label:u.label,fullName:u.fullName,cells:c.map((p,h)=>({count:p,diagonal:d===h}))}});return{headers:a,rows:l}}function wa(n){return n.source!==void 0&&n.source!==""?`source:${n.source}`:`layer:${n.name}`}function _i(n,e){let t=e.find(bu);if(t===void 0)return;let i=e.some(o=>o.epoch!==void 0)?fn(t):"";return{groupKey:i!==""?`cohort:${on(t)??n}:${i}`:n,group:e,metadata:t.metadata,metrics:t.metadata[xa],task:I(t.metadata[ye])}}function Pa(n){let e=new Map;for(let r of n){let i=wa(r),o=e.get(i);o===void 0&&(o=[],e.set(i,o)),o.push(r)}let t=new Set;for(let[r,i]of e){let o=_i(r,i);o!==void 0&&t.add(o.groupKey)}return t}function xu(n,e){let t=new Map,r=n.map(i=>{let o=wa(i),s=t.get(o);return s===void 0&&(s=[],t.set(o,s)),s.push(i),{spec:i,groupKey:o,group:s}});for(let i=r.length-1;i>=0;i--){let{spec:o,groupKey:s,group:a}=r[i];if(!oe(o)&&Ge(o,e))return _i(s,a)}for(let i=r.length-1;i>=0;i--){let{spec:o,groupKey:s,group:a}=r[i];if(!Ge(o,e))continue;let l=_i(s,a);if(l!==void 0)return l}}function Cu(n,e,t){let{groupKey:r,group:i,metadata:o,metrics:s,task:a}=n,l=new Map;for(let L of i){let _=gt(L.layerRole);_!==void 0&&!l.has(_)&&l.set(_,L)}let c=[];for(let L of Ii){let _=l.get(L);_!==void 0&&c.push({role:L,key:_.name,visible:Ge(_,t)})}let d;for(let L=c.length-1;L>=0;L--)if(c[L].visible){d=c[L].key;break}let u=c.map(L=>({key:L.key,role:L.role,label:vu(L.role),active:L.key===d})),p=new Set(i.map(L=>L.name)),h=Ot(e).find(L=>L.members.some(_=>p.has(_.name))),f=h===void 0?[]:Kt(h.members),m=f.some(L=>L.rasterLayers.some(_=>p.has(_.name)))?f.flatMap(L=>L.rasterLayers.map(_=>_.name)):c.map(L=>L.key),b=Su(o,s),P=(a===fe?yu:gu).map(L=>({label:L.label,value:L.format(s[L.field])}));if(a===fe)return{groupKey:r,roleButtons:u,siblingRasterKeys:m,...b===void 0?{}:{evalBanner:b},kpis:P,perClassRows:[]};let M=Lu(s[pu]),C=Eu(s[hu],M,o[au]);return{groupKey:r,roleButtons:u,siblingRasterKeys:m,...b===void 0?{}:{evalBanner:b},kpis:P,perClassRows:M,...C===void 0?{}:{confusionMatrix:C}}}function Ta(n,e){let t=xu(n,e);return t===void 0?void 0:Cu(t,n,e)}function Ia(n){let e=n.evalBanner?.mode===nr,t=e?"In-sample resubstitution":n.evalBanner?.mode===Ri?"Held-out test":"Validation",r=n.kpis.filter(o=>o.value!=="\u2014"&&o.label!=="n_evaluated").slice(0,2).map(o=>`${o.label} ${o.value}`);return{text:r.length>0?`${t} \xB7 ${r.join(" \xB7 ")}`:t,isWarning:e}}function wu(n,e){return n.roleButtons.length<2?E:y`
    <div
      class="metrics-role-switcher"
      role="group"
      aria-label="Supervised raster role"
    >
      ${su(n.roleButtons,t=>t.key,t=>{let r=t.active?"true":"false";return y`
            <button
              type="button"
              class="metrics-role-btn"
              aria-pressed=${r}
              @click=${()=>{e?.(t.key,n.siblingRasterKeys)}}
            >${t.label}</button>
          `})}
    </div>
  `}function Pu(n){return y`
    <div class="metrics-kpi-grid">
      ${n.map(e=>y`
          <div class="metrics-kpi-card">
            <span class="metrics-kpi-label">${e.label}</span>
            <span class="metrics-kpi-value">${e.value}</span>
          </div>
        `)}
    </div>
  `}function Tu(n){if(n===void 0)return E;let e=n.mode===nr;return y`
    <div class=${e?"metrics-eval-banner metrics-eval-resubstitution":"metrics-eval-banner metrics-eval-held-out"}>
      <div class="metrics-eval-title">
        <agys-icon name=${e?"warning":"verified"} size="sm"></agys-icon>
        <span>${n.title}</span>
      </div>
      <div>${n.detail}</div>
    </div>
  `}function Iu(n,e){if(n.length===0)return E;let t=e.expanded?"true":"false",r=e.expanded?"expand_more":"chevron_right";return y`
    <button
      type="button"
      class="metrics-per-class-toggle"
      aria-expanded=${t}
      @click=${e.onToggle}
    ><span>Per-class metrics (${n.length})</span><agys-icon
        name=${r}
      ></agys-icon></button>
    <div class="metrics-per-class-wrap" ?hidden=${!e.expanded}>
      <div class="metrics-table-scroll">
        <table class="metrics-table" aria-label="Per-class metrics">
          <thead>
            <tr>
              <th scope="col">Class</th>
              <th scope="col">Prod Acc</th>
              <th scope="col">User Acc</th>
              <th scope="col">F1</th>
              <th scope="col">n</th>
            </tr>
          </thead>
          <tbody>
            ${n.map(i=>y`
                <tr>
                  <td class="metrics-class-cell">${i.name}</td>
                  <td>${i.prodAcc}</td>
                  <td>${i.userAcc}</td>
                  <td>${i.f1}</td>
                  <td>${i.support}</td>
                </tr>
              `)}
          </tbody>
        </table>
      </div>
    </div>
  `}function Mu(n){if(n===void 0)return E;let e=n.rows.length;return y`
    <div class="metrics-cm-section">
      <div class="metrics-cm-caption">
        Confusion matrix (${e}×${e}, ref × pred)
      </div>
      <div class="metrics-table-scroll">
        <table class="metrics-table" aria-label="Confusion matrix">
          <thead>
            <tr>
              <th scope="col">Ref / Pred</th>
              ${n.headers.map(t=>y`<th scope="col" title=${t.fullName}>${t.label}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${n.rows.map(t=>y`
                <tr>
                  <td class="metrics-class-cell" title=${t.fullName}>
                    ${t.label}
                  </td>
                  ${t.cells.map(r=>{let i=r.diagonal?"metrics-cm-diag":"";return y`<td class=${i}>${r.count}</td>`})}
                </tr>
              `)}
          </tbody>
        </table>
      </div>
    </div>
  `}function Ma(n,e){return y`
    ${wu(n,e.onSelectRasterRole)}
    ${Tu(n.evalBanner)}
    ${Pu(n.kpis)}
    ${Iu(n.perClassRows,{expanded:e.perClassExpanded,onToggle:e.onTogglePerClass})}
    ${Mu(n.confusionMatrix)}
  `}import{customElement as Ru,property as rr}from"lit/decorators";import{classMap as _u}from"lit/directives/class-map.js";var Se=class extends V{constructor(){super();this.value="";this.selected=!1;this.disabled=!1;this.tooltip="";this.addEventListener("click",t=>{this.disabled&&t.stopImmediatePropagation()},{capture:!0})}connectedCallback(){super.connectedCallback(),Jn(this,"use tooltip, and put the label in its content.")}get control(){let t=this.parentElement;return t?.localName==="agys-segments"?t:null}willUpdate(){let t=this.control;t&&(this.selected=this.value===t.value)}get segmentClasses(){return _u({segment:!0,selected:this.selected,disabled:this.disabled})}render(){return y`<button
      type="button"
      class=${this.segmentClasses}
      ?disabled=${this.disabled}
      aria-pressed=${this.selected?"true":"false"}
      title=${this.tooltip||E}
    ><slot></slot></button>`}};Se.shadowRootOptions={...V.shadowRootOptions,delegatesFocus:!0},Se.styles=z`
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
  `,x([rr({reflect:!0})],Se.prototype,"value",2),x([rr({type:Boolean,reflect:!0})],Se.prototype,"selected",2),x([rr({type:Boolean,reflect:!0})],Se.prototype,"disabled",2),x([rr({type:String})],Se.prototype,"tooltip",2),Se=x([Ru("agys-segment")],Se);import{repeat as yr}from"lit/directives/repeat.js";import{customElement as ku,property as ki}from"lit/decorators";var Re=class extends V{constructor(){super();this.currentValue="";this.wrap=!1;this.dense=!1;this.refreshSegments=()=>{for(let t of this.segments)t.requestUpdate()};this.addEventListener("click",t=>{let r=t.target,i=r instanceof Element?r.closest("agys-segment"):null;if(!i||i.parentElement!==this)return;let o=this.value;if(i.value===o)return;this.value=i.value;let s=new Event("change",{bubbles:!0,cancelable:!0});this.dispatchEvent(s)||(this.value=o)})}get value(){return this.currentValue}set value(t){this.currentValue=t,this.refreshSegments()}connectedCallback(){super.connectedCallback(),this.setAttribute("role","group")}get segments(){return Array.from(this.children).filter(t=>t instanceof Se)}render(){return y`<slot @slotchange=${this.refreshSegments}></slot>`}};Re.styles=z`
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
  `,x([ki({reflect:!0})],Re.prototype,"value",1),x([ki({type:Boolean,reflect:!0})],Re.prototype,"wrap",2),x([ki({type:Boolean,reflect:!0})],Re.prototype,"dense",2),Re=x([ku("agys-segments")],Re);var Ra=15,Ba=.42,Au=14,Du=.2,Ou=10,ju=2,Nu=15,$u=.6,Fu=.35,za=3.2,Vu=-Math.PI/2+.05,Ku=Math.PI/2-.05,Bu=1.8,zu=.2,Hu=.55,Gu=1.75,Oi=4.5,Uu=1.75,_a=50,ka=15e3,Yu=8,Xu=7,ir=3.5,Bt="missing",sr="val:",Aa=new Intl.Collator(void 0,{numeric:!0}),Wu=new Set(["nan","null","none","na","n/a","#n/a"]),qu=.618033988749895,Da=[.78,.58,.88],Oa=[.88,.72],Ju=2025,Zu=Yn(Do);function ji(n){return Math.max(Du,Math.min(Ou,n))}function cr(n,e=Uu,t=Oi){if(!Number.isFinite(n)||n<=_a)return t;if(n>=ka)return e;let r=Math.log10(_a),i=Math.log10(ka),o=(Math.log10(n)-r)/(i-r);return t-o*(t-e)}function Ni(n){return Math.max(ju,Math.min(Nu,n))}function $i(n){return Math.max(Vu,Math.min(Ku,n))}function dr(){return{azimuth:$u,elevation:Fu,distance:za,panX:0,panY:0}}function Ha(n,e){if(n.length===0)return{midX:0,midY:0,midZ:0,scale:0};let t=1/0,r=-1/0,i=1/0,o=-1/0,s=1/0,a=-1/0;for(let h of n){let f=h[0],g=h[1];if(f<t&&(t=f),f>r&&(r=f),g<i&&(i=g),g>o&&(o=g),e===3){let m=h[2];m<s&&(s=m),m>a&&(a=m)}}let l=(t+r)/2,c=(i+o)/2,d=e===3?(s+a)/2:0,u=Math.max((r-t)/2,(o-i)/2,e===3?(a-s)/2:0),p=u>0?1/u:0;return{midX:l===0?0:l,midY:c===0?0:c,midZ:d===0?0:d,scale:p}}function Xe(n,e,t){let r=(n-e)*t;return r===0?0:r}function Ga(n,e,t){return n.map((r,i)=>{let o=r[0],s=r[1],a=e===3?r[2]:0;return{index:i,x:o,y:s,z:a,nx:Xe(o,t.midX,t.scale),ny:Xe(s,t.midY,t.scale),nz:e===3?Xe(a,t.midZ,t.scale):0}})}function Ua(n,e,t,r,i){return{cx:n/2+r,cy:e/2+i,radius:Math.min(n,e)*Ba*ji(t)}}function Ya(n,e){return n.cx+e*n.radius}function Xa(n,e){return n.cy-e*n.radius}function Fi(n,e,t,r,i,o){let s=Ua(e,t,r,i,o),a=new Array(n.length);for(let l=0;l<n.length;l++){let c=n[l];a[l]={index:c.index,screenX:Ya(s,c.nx),screenY:Xa(s,c.ny),depth:0,radiusScale:1}}return a}function Vi(n,e,t){let r=$i(t.elevation);return{cosAz:Math.cos(t.azimuth),sinAz:Math.sin(t.azimuth),cosEl:Math.cos(r),sinEl:Math.sin(r),dist:Ni(t.distance),cx:n/2+t.panX,cy:e/2+t.panY,fov:Math.min(n,e)*Ba*Bu}}function Ki(n,e,t,r,i){let o=e*n.cosAz-r*n.sinAz,s=e*n.sinAz+r*n.cosAz,a=t*n.cosEl-s*n.sinEl,l=t*n.sinEl+s*n.cosEl,c=Math.max(zu,n.dist-l),d=n.fov/c;i.screenX=n.cx+o*d,i.screenY=n.cy-a*d,i.depth=c,i.radiusScale=Math.max(Hu,Math.min(Gu,za/c))}function Bi(n,e,t){let r=Vi(n,e,t);return(i,o,s)=>{let a={screenX:0,screenY:0,depth:0,radiusScale:1};return Ki(r,i,o,s,a),a}}function Wa(n,e,t,r){let i=Vi(e,t,r),o=new Array(n.length);for(let s=0;s<n.length;s++){let a=n[s],l={index:a.index,screenX:0,screenY:0,depth:0,radiusScale:1};Ki(i,a.nx,a.ny,a.nz,l),o[s]=l}return o.sort((s,a)=>a.depth-s.depth),o}function zi(n,e,t){let r=null,i=1/0;for(let o=n.length-1;o>=0;o--){let s=n[o],a=Au*Math.max(1,s.radiusScale),l=s.screenX-e;if(Math.abs(l)>a)continue;let c=s.screenY-t;if(Math.abs(c)>a)continue;let d=l*l+c*c;d<=a*a&&d<i&&(i=d,r=s)}return r}function qa(n){let e=n.allCoordinates?.[n.activeMethod];if(e!==void 0)return e;if(n.activeMethod===Nt(n))return n.coordinates;throw new Error(`Active projection method '${n.activeMethod}' has no coordinates.`)}function ur(n){return n.activeMethod===Nt(n)?n.axes:ks(n.activeMethod,n.dimensions)}function pr(n,e,t,r){if(e!==H||t===void 0)return n;let i=t[r];return typeof i!="number"||!Number.isFinite(i)?n:`${n} (${(i*100).toFixed(1)}%)`}function Qu(n){let e=Math.max(0,Math.min(1,n))*255,t=Math.floor(e),r=e-t;return r>.5?t+1:r<.5||(t&1)===0?t:t+1}function ep(n,e,t,r,i){switch(n%6){case 1:return[r,e,t];case 2:return[t,e,i];case 3:return[t,r,e];case 4:return[i,t,e];case 5:return[e,t,r];default:return[e,i,t]}}function tp(n,e,t){let r=(n%1+1)%1*6,i=Math.floor(r),o=r-i,s=t*(1-e),a=t*(1-e*o),l=t*(1-e*(1-o)),[c,d,u]=ep(i,t,s,a,l),p=h=>Qu(h).toString(16).padStart(2,"0");return`#${p(c)}${p(d)}${p(u)}`}function ar(n,e=Nr){if(n>=0&&n<e.length)return e[n];let t=Math.max(0,n-e.length),r=t*qu%1,i=Da[t%Da.length],o=Oa[t%Oa.length];return tp(r,i,o)}function or(n,e=0,t=Nr){let r=new Set,i=[];for(let l of n){let c=l.trim();if(c.length===0)continue;r.add(c.toLowerCase());let d=Un(c);d!==void 0&&(r.add(`${d[0]},${d[1]},${d[2]}`),i.push(d))}let o="",s=-1,a=n.length+32;for(let l=0;l<a;l++){let c=ar(Math.max(0,e+l),t);if(r.has(c.toLowerCase()))continue;let d=Un(c);if(d!==void 0&&r.has(`${d[0]},${d[1]},${d[2]}`))continue;if(i.length===0||d===void 0)return c;let u=1/0;for(let p of i){let h=d[0]-p[0],f=d[1]-p[1],g=d[2]-p[2],m=h*h+f*f+g*g;if(m<u&&(u=m,u<=s))break}if(u>=Ju)return c;u>s&&(s=u,o=c)}return o||ar(Math.max(0,e),t)}function np(n,e){let t=Math.max(0,Math.min(1,n)),r=e.length-1,i=t*r,o=Math.min(r-1,Math.floor(i)),s=i-o,a=e[o],l=e[o+1],c=Math.round(a[0]+(l[0]-a[0])*s),d=Math.round(a[1]+(l[1]-a[1])*s),u=Math.round(a[2]+(l[2]-a[2])*s);return`rgb(${c}, ${d}, ${u})`}function ja(n){let e=n.length;if(e===0)return[0,1];let t=new Float64Array(n).sort(),r=Math.floor(.02*(e-1)),i=Math.ceil(.98*(e-1));return[t[r],t[i]]}function Ai(n,e){return{kind:"uniform",sampleColors:Array.from({length:n},()=>e)}}function rp(n,e){if(n===void 0)return;if(Object.prototype.hasOwnProperty.call(n,e))return n[e];let t=e.trim().toLowerCase();for(let[r,i]of Object.entries(n))if(r.toLowerCase()===t)return i;for(let r of Object.values(n))if(r.task===he?ci(e,r.targetColumn,void 0,r.companionColumn):r.targetColumn.trim().toLowerCase()===t)return r}function ip(n){switch(n){case"n:1":return"s:true";case"s:true":return"n:1";case"n:0":return"s:false";case"s:false":return"n:0";default:return}}function gn(n,e){let t=Ue(e),r=n.get(t);if(r!==void 0)return r;let i=ip(t);return i===void 0?void 0:n.get(i)}function Ja(n){let e=new Map,t=new Map;if(n===void 0)return{byCode:e,byName:t};let r=n.classes,i=n.visParams?.palette;if(r!==void 0&&r.length>0)for(let o=0;o<r.length;o++){let s=r[o],l={color:s.color??(i!==void 0?de(i[s.index??o]):void 0),name:s.name,code:s.code};e.set(Ue(s.code),l);let c=s.name.trim().toLowerCase();c.length>0&&!t.has(c)&&t.set(c,l)}else if(i!==void 0&&i.length>0){let o=Math.round(n.visParams?.min??0);for(let s=0;s<i.length;s++){let a=de(i[s]),l=o+s,c={color:a,name:String(l),code:l};e.set(Ue(l),c)}}return{byCode:e,byName:t}}function Za(n,e,t){return gn(n.byCode,e)??n.byName.get(t.trim().toLowerCase())}function Qa(n,e,t,r){let i=un(n);if(i.length===0)return;let o=e.trim().toLowerCase(),s=[];t?.companionColumn!==void 0&&s.push(t.companionColumn),t?.targetColumn!==void 0&&s.push(t.targetColumn),r?.companionColumn!==void 0&&s.push(r.companionColumn),r!==void 0&&s.push(r.targetColumn),s.push(...dt(e));for(let a of s){let l=a.trim().toLowerCase();if(l.length===0||l===o||l.endsWith("_name"))continue;let c=i.find(d=>d.toLowerCase()===l);if(c!==void 0)return c}}function op(n,e){let t=[],r=[];for(let i=0;i<n.length;i++){let o=n[i],s=e?typeof o.code=="number"&&o.code<0:o.count!==void 0&&o.count<2,a={cls:o,origIdx:i,isSecondary:s};s?r.push(a):t.push(a)}return t.sort((i,o)=>dn(i.cls.code,o.cls.code)),r.sort((i,o)=>dn(i.cls.code,o.cls.code)),{sortedEntries:[...t,...r],validQuota:t.length}}function sp(n,e,t,r,i,o){if(n.color!==void 0)return n.color;if(o!==void 0){if(o.length===r)return de(o[n.index??e]);if(t<i){let s=n.index!==void 0&&n.index<i?n.index:t;return de(o[s])}}}function ap(n,e,t,r){return t?r&&(e===String(n)||e===`Noise (${n})`)?`Cluster ${n} (Noise)`:!r&&e===String(n)?`Cluster ${n}`:e:e}function el(n,e,t,r,i,o){if(i!==void 0){if(o!==void 0){let s=gn(n,o);if(s!==void 0)return s}if(r.length>0){let s=e.get(r);if(s!==void 0)return s}return t!==void 0?gn(n,t):void 0}if(t!==void 0){let s=gn(n,t);if(s!==void 0)return s}return r.length>0?e.get(r):void 0}function Na(n,e,t,r,i,o){let s=e===G,a=t.classes??[],{sortedEntries:l,validQuota:c}=op(a,s),d=t.visParams?.palette,u=Ja(r),p=u.byCode.size>0||u.byName.size>0,h=[],f=[],g=[];for(let S=0;S<l.length;S++){let{cls:v,origIdx:k}=l[S],O=sp(v,k,S,a.length,c,d),N=Za(u,v.code,v.name),J=N?.color,T=s&&typeof v.code=="number"&&v.code<0,D=O??J??(T?o:void 0);D===void 0&&(p?(D="",g.push(S)):D=ar(S,i)),D.length>0&&!T&&f.push(D);let B=N?.name&&v.name===String(v.code)?N.name:v.name,$=ap(v.code,B,s,T),Le=s?String(v.code):`${sr}${v.code}:${$}`;h.push({code:v.code,name:$,key:Le,color:D})}for(let S=0;S<g.length;S++){let v=g[S],k=or(f,l.length+S,i);h[v].color=k,f.push(k)}let m=new Map,b=new Map,w=new Map;for(let S of h){m.set(Ue(S.code),S);let v=S.name.trim().toLowerCase();v.length>0&&!b.has(v)&&b.set(v,S),w.set(S.key,0)}let P=n.nSamples,M=new Array(P),C=new Array(P),L=0;if(s&&n.clusterIds!==void 0){let S=!1;for(let v=0;v<P;v++){let k=n.clusterIds[v];if(!Number.isFinite(k)){L++,M[v]=Bt,C[v]=o;continue}let O=gn(m,k);if(O===void 0){let N=k<0,J=N?o:or(f,h.length,i);N||f.push(J);let T=String(k);O={code:k,name:N?`Cluster ${k} (Noise)`:`Cluster ${k}`,key:T,color:J},h.push(O),m.set(Ue(k),O),w.set(T,0),S=!0}M[v]=O.key,C[v]=O.color,w.set(O.key,(w.get(O.key)??0)+1)}S&&h.sort((v,k)=>{let O=typeof v.code=="number"&&v.code<0,N=typeof k.code=="number"&&k.code<0;return O!==N?O?1:-1:dn(v.code,k.code)})}else{let S=Qa(n.metadata,e,t,r);for(let v=0;v<P;v++){let k=n.metadata[v],O=mt(k,e);if(bt(O)){L++,M[v]=Bt,C[v]=o;continue}let N=Me(O),J=lr(O),T=J.toLowerCase(),D=S!==void 0?mt(k,S):void 0,B=D===void 0||bt(D)?void 0:Me(D),$=el(m,b,N,T,S,B);if($===void 0){let Le=B??N??J,ue=or(f,h.length,i);f.push(ue);let Lt=`${sr}${Le}:${J}`;$={code:Le,name:J,key:Lt,color:ue},h.push($),m.set(Ue(Le),$),T.length>0&&b.set(T,$),w.set(Lt,0)}M[v]=$.key,C[v]=$.color,w.set($.key,(w.get($.key)??0)+1)}}let _=[];for(let S of h){let v=w.get(S.key)??0;v>0&&_.push({key:S.key,label:S.name,color:S.color,count:v})}return L>0&&_.push({key:Bt,label:"(Missing)",color:o,count:L}),{kind:"categorical",columnKey:e,categories:_,sampleColors:C,sampleCategoryKeys:M,categoryIndices:Hi(M)}}function lp(n,e,t){let r=new Map;for(let d of n)r.set(d,(r.get(d)??0)+1);let i=[],o=[];for(let d of r.keys())d<0?o.push(d):i.push(d);i.sort((d,u)=>d-u),o.sort((d,u)=>d-u);let s=new Map,a=[];for(let d=0;d<i.length;d++){let u=i[d],p=String(u),h=e[d%e.length];s.set(p,h),a.push({key:p,label:`Cluster ${u}`,color:h,count:r.get(u)??0})}for(let d of o){let u=String(d);s.set(u,t),a.push({key:u,label:`Cluster ${d} (Noise)`,color:t,count:r.get(d)??0})}let l=[],c=[];for(let d of n){let u=String(d);c.push(u),l.push(s.get(u)??t)}return{kind:"categorical",columnKey:G,categories:a,sampleColors:l,sampleCategoryKeys:c,categoryIndices:Hi(c)}}function mt(n,e){return n!==void 0&&Object.prototype.hasOwnProperty.call(n,e)?n[e]:void 0}function bt(n){if(n==null)return!0;if(typeof n=="number")return!Number.isFinite(n);if(typeof n!="string")return!1;let e=n.trim();return e.length===0||Wu.has(e.toLowerCase())}function lr(n){return typeof n=="string"?n.trim():String(n)}function cp(n,e){if(e.trim().toLowerCase().endsWith("_name"))return!1;let t=un(n.metadata);if(t.length===0)return!1;let r=dt(e);for(let i of r){if(!i.toLowerCase().endsWith("_name"))continue;let o=t.find(d=>d.toLowerCase()===i.toLowerCase());if(o===void 0)continue;let s=!0,a=!1,l=new Map,c=new Map;for(let d=0;d<n.nSamples;d++){let u=n.metadata[d],p=mt(u,e),h=mt(u,o),f=bt(p),g=bt(h);if(f!==g){s=!1;break}if(f)continue;(typeof h=="boolean"||re(h)===void 0)&&(a=!0);let m=Ue(Me(p)??lr(p)),b=lr(h),w=l.get(m),P=c.get(b);if(w!==void 0&&w!==b||P!==void 0&&P!==m){s=!1;break}w===void 0&&(l.set(m,b),c.set(b,m))}if(s&&l.size>0&&a)return!0}return!1}function dp(n,e,t,r,i,o,s,a,l){let c=s?.task===fe?s.visParams:void 0,d=a?.task===fe?a.visParams:void 0,u=c?.explicitMin===!0?c.min:void 0,p=c?.explicitMax===!0?c.max:void 0,h=u??d?.min??c?.min,f=p??d?.max??c?.max;u!==void 0&&p===void 0&&f!==void 0&&f<=u&&(f=c?.max!==void 0&&c.max>u?c.max:void 0),p!==void 0&&u===void 0&&h!==void 0&&h>=p&&(h=c?.min!==void 0&&c.min<p?c.min:void 0);let g=c?.palette!==void 0&&c.palette.length>0?c.palette:d?.palette!==void 0&&d.palette.length>0?d.palette:void 0,{css:m,rgbStops:b}=(g!==void 0?Yn(g):void 0)??Zu,w=h??(f!==void 0&&r.length>0?ja(r)[0]:r.length>0?i:0),P=f??(h!==void 0&&r.length>0?ja(r)[1]:r.length>0?o:1);w>=P&&(h!==void 0&&f===void 0?P=Math.max(o,w)+1e-6:f!==void 0&&h===void 0?w=Math.min(i,P)-1e-6:u===void 0&&p===void 0&&r.length>0&&o>i?(w=i,P=o):w>P&&(P=w+1e-6));let M=P-w,C=new Array(e);for(let L=0;L<e;L++){let _=t[L];if(_===null)C[L]=l;else{let S=M>0?(_-w)/M:.5;C[L]=np(S,b)}}return{kind:"continuous",columnKey:n,min:w,max:P,gradientCss:m,sampleColors:C}}var up=1,$a=new WeakMap;function pp(n){let e=$a.get(n);return e===void 0&&(e=up++,$a.set(n,e)),e}var Fa=new WeakMap,hp=32;function fp(n,e,t,r,i,o){if(e===void 0||e===Y)return Ai(n.nSamples,i[0]);if(e===G){if(n.clusterIds===void 0)return Ai(n.nSamples,i[0]);if(n.clusterIds.length!==n.nSamples)throw new Error(`clusterIds length (${n.clusterIds.length}) must match nSamples (${n.nSamples}).`);return t!==void 0&&t.task===he&&t.classes!==void 0&&t.classes.length>0?Na(n,e,t,r,i,o):lp(n.clusterIds,i,o)}let s=!1,a=0,l=!0,c=!1,d=1/0,u=-1/0,p=new Set,h=new Array(n.nSamples),f=[];for(let T=0;T<n.nSamples;T++){let D=mt(n.metadata[T],e);if(D!==void 0&&(s=!0),bt(D)){h[T]=null;continue}if(typeof D=="boolean"){l=!1,h[T]=null;continue}let B=re(D);if(B===void 0){l=!1,h[T]=null;continue}let $=B===0?0:B;h[T]=$,a++,f.push($),$<d&&(d=$),$>u&&(u=$),c||(Number.isInteger($)?p.size<=Ra&&p.add($):c=!0)}let g=r?.task??t?.task;if(!s&&t===void 0)return Ai(n.nSamples,i[0]);if(g!==void 0?g===fe:a>0&&l&&(c||p.size>Ra&&!cp(n,e)))return dp(e,n.nSamples,h,f,d,u,t,r,o);if(t!==void 0&&t.task===he&&t.classes!==void 0&&t.classes.length>0)return Na(n,e,t,r,i,o);let b=Ja(r),w=b.byCode.size>0||b.byName.size>0,P=w?Qa(n.metadata,e,t,r):void 0,M=new Map,C=new Map,L=new Array(n.nSamples),_=0;for(let T=0;T<n.nSamples;T++){let D=n.metadata[T],B=mt(D,e);if(bt(B)){_++,L[T]=Bt;continue}let $=h[T],Le=l&&$!==null?String($):lr(B),ue=Me(B),Lt=w&&P!==void 0?mt(D,P):void 0,ao=Lt===void 0||bt(Lt)?void 0:Me(Lt),Et=w?el(b.byCode,b.byName,ue,Le.toLowerCase(),P,ao):void 0,Ut=Et!==void 0&&!(Et.name===String(Et.code)&&Le!==Et.name)?Et.name:Le,Wl=Et?.code??ao??ue??Le;C.has(Ut)||C.set(Ut,Wl),L[T]=`${sr}${Ut}`,M.set(Ut,(M.get(Ut)??0)+1)}let S=Array.from(M.keys());w?S.sort((T,D)=>{let B=dn(C.get(T),C.get(D));return B!==0?B:Aa.compare(T,D)}):l?S.sort((T,D)=>Number(T)-Number(D)):S.sort(Aa.compare);let v=new Map,k=[],O=[],N=[];for(let T=0;T<S.length;T++){let D=S[T],B=`${sr}${D}`,$=C.get(D),ue=(w?Za(b,$,D):void 0)?.color;ue===void 0&&(w?(ue="",N.push(T)):ue=ar(T,i)),ue.length>0&&O.push(ue),v.set(B,ue),k.push({key:B,label:D,color:ue,count:M.get(D)??0})}for(let T=0;T<N.length;T++){let D=N[T],B=or(O,S.length+T,i);O.push(B);let $=k[D];v.set($.key,B),k[D]={...$,color:B}}_>0&&(v.set(Bt,o),k.push({key:Bt,label:"(Missing)",color:o,count:_}));let J=new Array(n.nSamples);for(let T=0;T<n.nSamples;T++)J[T]=v.get(L[T])??o;return{kind:"categorical",columnKey:e,categories:k,sampleColors:J,sampleCategoryKeys:L,categoryIndices:Hi(L)}}function tl(n,e,t,r=[]){if(e.length===0)throw new Error("paletteColors must contain at least one color.");let i=n.colorBy??(n.clusterIds!==void 0?G:void 0),o=i!==void 0&&i!==Y?rp(n.columnSpecs,i):void 0,s=i!==void 0&&i!==Y?Vs(i,r,o?.companionColumn,o?.task!==fe):void 0,a=i===G&&n.clusterIds!==void 0?String(pp(n.clusterIds)):"",l=[String(n.nSamples),i??"",a,zs(o),ui(s),e.join(","),t].join("\0"),c=Fa.get(n.metadata);if(c===void 0)c=new Map,Fa.set(n.metadata,c);else{let u=c.get(l);if(u!==void 0)return u;c.size>=hp&&c.clear()}let d=fp(n,i,o,s,e,t);return c.set(l,d),d}function Hi(n){let e=new Map;for(let t=0;t<n.length;t++){let r=n[t],i=e.get(r);i===void 0?e.set(r,[t]):i.push(t)}return e}function nl(n){let e=[];for(let t=0;t<n.length-1;t++){let r=n[t],i=n[t+1],o=i.x-r.x,s=i.y-r.y,a=Math.hypot(o,s);if(a<Yu)continue;let l=o/a,c=s/a,d=(r.x+i.x)/2,u=(r.y+i.y)/2,p=Xu/2,h={x:d+l*p,y:u+c*p},f=d-l*p,g=u-c*p,m={x:f+c*ir,y:g-l*ir},b={x:f-c*ir,y:g+l*ir};e.push({tip:h,leftWing:m,rightWing:b})}return e}function rl(n,e,t,r,i,o,s){if(n.length===0)return[];let a=Ua(t,r,i,o,s);return n.map(l=>{let c=l.points.map(d=>({x:Ya(a,Xe(d[0],e.midX,e.scale)),y:Xa(a,Xe(d[1],e.midY,e.scale))}));return{trajectoryId:l.trajectoryId,indices:l.indices,vertices:c,arrows:nl(c)}})}function il(n,e,t,r,i,o){if(n.length===0)return[];let s=Vi(r,i,o),a={screenX:0,screenY:0,depth:0,radiusScale:1},l=n.map(c=>{let d=0,u=c.points.map(h=>{let f=Xe(h[0],t.midX,t.scale),g=Xe(h[1],t.midY,t.scale),m=e===3?Xe(h[2],t.midZ,t.scale):0;return Ki(s,f,g,m,a),d+=a.depth,{x:a.screenX,y:a.screenY}}),p=c.points.length>0?d/c.points.length:0;return{trajectory:{trajectoryId:c.trajectoryId,indices:c.indices,vertices:u,arrows:nl(u)},meanDepth:p}});return l.sort((c,d)=>d.meanDepth-c.meanDepth),l.map(c=>c.trajectory)}var Va=new WeakMap;function yp(n){if(n.length===0||n[0].length<3)return null;let e=1/0,t=1/0,r=-1/0,i=-1/0;for(let[o,s]of n[0])o<e&&(e=o),o>r&&(r=o),s<t&&(t=s),s>i&&(i=s);return{rings:n,minLon:e,minLat:t,maxLon:r,maxLat:i}}function gp(n){let e=Va.get(n);if(e===void 0){let t=ve(n),r=t.type===De?[t.coordinates]:t.coordinates,i=[];for(let o of r){let s=yp(o);s!==null&&i.push(s)}e=i,Va.set(n,e)}return e}function Ka(n,e,t){if(t.length<3)return!1;let r=!1;for(let i=0,o=t.length-1;i<t.length;o=i++){let[s,a]=t[i],[l,c]=t[o];a>e!=c>e&&n<(l-s)*(e-a)/(c-a)+s&&(r=!r)}return r}function Di(n,e,t){if(n<t.minLon||n>t.maxLon||!Ka(n,e,t.rings[0]))return!1;for(let r=1;r<t.rings.length;r++)if(Ka(n,e,t.rings[r]))return!1;return!0}function mp(n,e,t){return e<t.minLat||e>t.maxLat?!1:Di(n,e,t)||Di(n+ae,e,t)||Di(n-ae,e,t)}function ol(n,e,t){if(!Number.isFinite(n)||!Number.isFinite(e)||e<wt||e>Pt)return!1;let r=Ce(n);for(let i of gp(t))if(mp(r,e,i))return!0;return!1}function mn(n,e){let t=new Set;for(let r of n)Number.isInteger(r)&&r>=0&&r<e&&t.add(r);return t}function sl(n,e){let t=new Set;for(let r of n){let i=e[r];i!==void 0&&t.add(i)}return t}function Gi(n,e){return e===void 0||e.length===0||n.size<e.length?!1:e.every(t=>n.has(t))}function al(n,e,t){let r=new Set(e);if(r.size===0)return new Set(n);let i=Gi(n,e),o=new Set(t?n:[]);if(t)for(let s of r)i?o.delete(s):o.add(s);else if(i&&n.size===r.size)o.clear();else for(let s of r)o.add(s);return o}var bp="linear_probe_n_splits",ll="shared_groups_warning",vp="benchmark_split",Sp="_mean",Lp="_std",bl=[{field:"silhouette_64d_cosine",label:"Silhouette (64D cos)"},{field:"davies_bouldin_64d",label:"Davies-Bouldin (64D)"},{field:"silhouette_projected",label:"Silhouette (projected)",projected:!0},{field:"davies_bouldin_projected",label:"Davies-Bouldin (projected)",projected:!0}],Ep=new Set(bl.filter(n=>n.projected).map(n=>n.field)),xp=[{field:"linear_probe_f1_macro",label:"F1 macro"},{field:"linear_probe_balanced_accuracy",label:"Balanced Acc"},{field:"linear_probe_auc",label:"ROC AUC"},{field:"linear_probe_r2",label:"R\xB2"},{field:"linear_probe_pearson_r",label:"Pearson r"},{field:"linear_probe_rmse",label:"RMSE"}],Cp=[{field:"test_macro_f1",label:"Test F1 macro"},{field:"test_balanced_accuracy",label:"Test Balanced Acc"},{field:"test_accuracy",label:"Test Acc"},{field:"test_roc_auc",label:"Test ROC AUC"},{field:"test_r2",label:"Test R\xB2"},{field:"test_pearson_r",label:"Test Pearson r"},{field:"test_rmse",label:"Test RMSE"}],wp=10,Pp=360,Tp=280,Ip=1.35,Mp=1.5,Rp=3.5,_p=4.5,kp=.22,Ap=1.1,cl=2,Dp=.3,dl=11,ul=4,Op=1.25,jp=2.2,Np=.55,$p=.18,Fp=.14,Vp=1.25,Kp=[4,3],Bp=5,hr=1,Ui=8,zp=16,Hp=12,Gp=12,zt=8,Up=5,Xi=60,Yi=3,pl=1.08,hl=.92,fl=.008,fr=Math.PI*2;function Ht(n){return`rgb(${n.r}, ${n.g}, ${n.b})`}function yl(n,e){return`rgba(${n.r}, ${n.g}, ${n.b}, ${e})`}function gl(n){return n.currentTarget instanceof Re?n.currentTarget.value:null}function Yp(n){switch(n){case H:return"PCA";case Ie:return"UMAP";case Oe:return"t-SNE";default:return n}}function Xp(n,e){if(n.size!==e.size)return!1;for(let t of n)if(!e.has(t))return!1;return!0}function Wp(n){return n?y`
    <div class="scatter-diagnostics-warning" role="note">
      <agys-icon name="warning" size="sm"></agys-icon>
      <span>${n}</span>
    </div>
  `:E}function vl(n){return n===G?"Unsupervised Cluster":n}function Sl(n){return y`
    ${n.chips.length>0?y`
          <div class="scatter-diagnostics-metrics">
            ${yr(n.chips,e=>e.key,e=>y`
                <span class="scatter-metric-chip">
                  <span>${e.label}</span>
                  <span class="scatter-metric-value">${e.value}</span>
                </span>
              `)}
          </div>
        `:E}
    ${Wp(n.warning)}
  `}function qp(n){let e=n.slice(0,Xi);return{categories:e,hiddenCount:n.length-e.length}}function Jp(n){let{isCategorySelected:e,isCategoryDimmed:t,onToggleCategory:r}=n,{categories:i,hiddenCount:o}=qp(n.categories);return y`
    <div class="scatter-legend-list">
      ${yr(i,s=>s.key,s=>{let a=e?.(s.key)?"true":"false",l=!!t?.(s.key);return y`
            <button
              type="button"
              class="scatter-legend-row"
              data-category=${s.key}
              ?data-dimmed=${l}
              aria-pressed=${a}
              @click=${c=>{r?.(s.key,c.shiftKey||c.metaKey||c.ctrlKey)}}
            >
              <span class="scatter-legend-swatch-group">
                <span
                  class="scatter-legend-dot"
                  style=${`background-color: ${s.color}`}
                ></span>
                <span class="scatter-legend-label" title=${s.label}
                  >${s.label}</span
                >
              </span>
              <span class="scatter-legend-count">${s.count}</span>
            </button>
          `})}
      ${o>0?y`<div class="scatter-legend-more">
            +${o} more categories
          </div>`:E}
    </div>
  `}function Wi(n){return n.kind==="continuous"?Qp(n):Jp(n)}function ml(n,e,t,r=!0){for(let i of t){if(i.projected&&!r)continue;let o=ie(e[i.field]);o!==void 0&&n.push({key:i.field,label:i.label,value:ut(o)})}}function Zp(n,e=!0){let t=[];ml(t,n,bl,e);let r=ie(n[bp]),i=r!==void 0&&Number.isInteger(r)&&r>0?`${r}-fold CV`:"CV";for(let a of xp){let l=ie(n[`${a.field}${Sp}`]);if(l===void 0)continue;let c=ie(n[`${a.field}${Lp}`]);t.push({key:a.field,label:`${i} ${a.label}`,value:c===void 0?ut(l):`${ut(l)} \xB1 ${ut(c)}`})}let o=I(n[ll])??null,s=n[vp];return R(s)&&(ml(t,s,Cp),o=I(s[ll])??o),{chips:t,warning:o}}function Ll(n,e={}){let t=e.includeProjected??!0,r=e.extraChips??[],i=n!==void 0&&n[Ko]===!0?Zp(n,t):void 0,o=i?.chips??[],s=i?.warning??null,a=[...o,...r];if(a.length===0&&s===null)return;let c=s!==null||o.some(p=>!Ep.has(p.key))?"64D Probe":"Active View",d=a.slice(0,2).map(p=>`${p.label} ${p.value}`);return{text:d.length>0?`${c} \xB7 ${d.join(" \xB7 ")}`:c,chips:a,warning:s}}function Qp(n){return y`
    <div class="scatter-colorbar">
      <div
        class="scatter-viridis-bar"
        style=${`background: ${n.gradientCss}`}
      ></div>
      <div class="scatter-colorbar-range">
        <span>${pt(n.min)}</span>
        <span>${pt(n.max)}</span>
      </div>
    </div>
  `}var gr=class{root;callbacks;headerHost;canvasWrap;canvas;accentProbeEl;paletteProbeEls;noiseProbeEl;selectionStatusPill;selectionStatusEl;toolsHost;tooltipHost;ctx;abortController=new AbortController;resizeObserver=null;projection=null;lastSourceKey=null;viewDimension="2d";pointerMode="navigate";showTrajectories=!0;scatterBounds={midX:0,midY:0,midZ:0,scale:0};normalizedPoints=[];geometryRevision=0;pointProjectionKey=null;trajectoryProjectionKey=null;projectedPoints=[];projectedTrajectories=[];trajectoryBySampleIndex=new Map;supervisedTargets=[];supervisedTargetsKey="";colorEncoding=null;selectedIndices=new Set;hoveredIndex=null;externalHoverIndex=null;scheduledFrameId=null;scheduledHoverFrameId=null;pendingHoverClient=null;zoom2D=1;pan2DX=0;pan2DY=0;camera3D=dr();dragState=null;boxRect=null;theme;constructor(e,t){this.root=e,this.callbacks=t,this.root.textContent="",this.root.classList.add("scatter-pane"),this.headerHost=F("div","scatter-header"),this.canvasWrap=F("div","scatter-canvas-wrap"),this.canvas=document.createElement("canvas"),this.canvas.className="scatter-canvas-el",this.canvas.role="img",this.canvas.ariaLabel="Embedding scatter plot",this.accentProbeEl=F("span","scatter-theme-probe"),this.accentProbeEl.ariaHidden="true";let r=[];for(let i=0;i<wp;i++){let o=F("span","scatter-palette-probe");o.style.color=`var(--alphaearth-cat-${i})`,this.accentProbeEl.appendChild(o),r.push(o)}this.paletteProbeEls=r,this.noiseProbeEl=F("span","scatter-palette-probe"),this.noiseProbeEl.style.color="var(--alphaearth-cat-noise)",this.accentProbeEl.appendChild(this.noiseProbeEl),this.selectionStatusPill=F("div","scatter-selection-status"),this.selectionStatusEl=document.createElement("agys-status"),this.selectionStatusPill.appendChild(this.selectionStatusEl),this.tooltipHost=F("div","scatter-tooltip"),this.tooltipHost.hidden=!0,this.canvasWrap.appendChild(this.canvas),this.canvasWrap.appendChild(this.accentProbeEl),this.canvasWrap.appendChild(this.selectionStatusPill),this.canvasWrap.appendChild(this.tooltipHost),this.toolsHost=F("div","scatter-tools"),this.toolsHost.role="toolbar",this.toolsHost.ariaLabel="Scatter tools",this.canvasWrap.appendChild(this.toolsHost),this.root.appendChild(this.headerHost),this.root.appendChild(this.canvasWrap),this.ctx=this.canvas.getContext("2d"),this.theme=this.resolveThemeColors(),this.bindPointerEvents(),this.observeResize()}update(e,t,r){this.cancelScheduledHover();let i=this.projection,o=se(e,t),s=this.lastSourceKey!==o;this.selectedIndices=mn(e.selectedIndices??[],e.nSamples),this.projection=e;let a=this.supervisedTargets,l=this.supervisedTargetsKey,c=!1;r!==void 0?(a=r,l=$t(r),c=l!==this.supervisedTargetsKey):s&&(a=[],l="",c=this.supervisedTargetsKey!==""),this.supervisedTargets=a,this.supervisedTargetsKey=l,s&&(this.lastSourceKey=o,this.viewDimension=e.dimensions===3?"3d":"2d",this.pointerMode="navigate",this.showTrajectories=!0,this.zoom2D=1,this.pan2DX=0,this.pan2DY=0,this.camera3D=dr(),this.externalHoverIndex=null,this.dragState&&this.canvas.hasPointerCapture?.(this.dragState.pointerId)&&this.canvas.releasePointerCapture(this.dragState.pointerId),this.dragState=null,this.boxRect=null);let d=`${e.title}, ${e.nSamples} samples`;this.canvas.ariaLabel!==d&&(this.canvas.ariaLabel=d),s||i===null||i.activeMethod!==e.activeMethod?(this.resetInternalHover(),this.recomputeProjectionGeometry()):(i.colorBy!==e.colorBy||i.metadata!==e.metadata||i.columnSpecs!==e.columnSpecs||i.clusterIds!==e.clusterIds||c)&&this.recomputeColorEncoding(),this.renderAll()}setExternalHover(e){let t=Math.min(this.projection?.nSamples??0,this.normalizedPoints.length),r=e!==null&&Number.isInteger(e)&&e>=0&&e<t?e:null;this.externalHoverIndex!==r&&(this.externalHoverIndex=r,this.renderCanvas(),this.renderTooltip())}refreshTheme(){this.theme=this.resolveThemeColors(),this.projection&&(this.recomputeColorEncoding(),this.renderCanvas())}getColorEncoding(){return this.colorEncoding}getNoiseColor(){return this.theme.noiseColor}getProjectedPoints(){if(this.projection){let{width:e,height:t}=this.measureViewportSize();this.ensureProjected(e,t)}return this.projectedPoints}getViewDimension(){return this.viewDimension}clearSelection(){this.applySelection([])}toggleCategorySelection(e,t){let r=this.colorEncoding?.kind==="categorical"?this.colorEncoding.categoryIndices.get(e):void 0;!r||r.length===0||this.applySelection(al(this.selectedIndices,r,t))}destroy(){this.cancelScheduledRender(),this.cancelScheduledHover(),this.abortController.abort(),this.resizeObserver?.disconnect(),this.resizeObserver=null,K(E,this.headerHost),K(E,this.tooltipHost),K(E,this.toolsHost),this.root.textContent="",this.projection=null,this.pointProjectionKey=null,this.trajectoryProjectionKey=null,this.normalizedPoints=[],this.projectedPoints=[],this.projectedTrajectories=[],this.trajectoryBySampleIndex.clear(),this.supervisedTargets=[],this.supervisedTargetsKey="",this.colorEncoding=null}resolveThemeColors(){let{background:e,ink:t}=Ke(this.canvasWrap),{background:r,ink:i}=Ke(this.accentProbeEl),o=this.paletteProbeEls.map(l=>Ht(Ke(l).ink)),s=Ht(Ke(this.noiseProbeEl).ink),a=getComputedStyle(this.canvasWrap).getPropertyValue("--agys-font-mono").trim();return{canvasBg:Ht(e),ink:Ht(t),inkSoft:Ht(i),axisStroke:yl(i,Dp),accent:Ht(r),accentFill:yl(r,Fp),fontMono:a||"monospace",paletteColors:o,noiseColor:s}}recomputeProjectionGeometry(){let e=this.projection;if(!e)return;let t=qa(e);this.scatterBounds=Ha(t,e.dimensions),this.normalizedPoints=Ga(t,e.dimensions,this.scatterBounds),this.geometryRevision++,this.trajectoryBySampleIndex=new Map;for(let r of Gn(e))for(let i of r.indices)this.trajectoryBySampleIndex.has(i)||this.trajectoryBySampleIndex.set(i,r);this.recomputeColorEncoding()}recomputeColorEncoding(){let e=this.projection;if(!e){this.colorEncoding=null;return}this.colorEncoding=tl(e,this.theme.paletteColors,this.theme.noiseColor,this.supervisedTargets)}renderAll(){this.syncSelectionStatus(),this.renderHeader(),this.renderTools(),this.renderCanvas(),this.renderTooltip()}syncSelectionStatus(){let e=this.selectedIndices.size,t=this.projection?.nSamples??0,r=e>0;this.selectionStatusPill.classList.toggle("active",r),this.selectionStatusEl.message=r?`${e} of ${t} samples selected`:""}renderMethodControl(e){let t=e.availableMethods;return t.length<=1?E:y`
      <agys-segments
        dense
        aria-label="Projection method"
        .value=${e.activeMethod}
        @change=${r=>{let i=gl(r),o=t.find(s=>s===i);o&&this.handleMethodSelect(o)}}
      >
        ${yr(t,r=>r,r=>y`
            <agys-segment value=${r} data-method=${r}
              >${Yp(r)}</agys-segment
            >
          `)}
      </agys-segments>
    `}renderDimensionControl(e){return e.dimensions!==3?E:y`
      <agys-segments
        dense
        aria-label="Projection dimensions"
        .value=${this.viewDimension}
        @change=${t=>{let r=gl(t);(r==="2d"||r==="3d")&&this.handleDimensionChange(r)}}
      >
        <agys-segment value="2d" data-dim="2d">2D</agys-segment>
        <agys-segment value="3d" data-dim="3d">3D</agys-segment>
      </agys-segments>
    `}renderHeader(){let e=this.projection;if(!e)return;let t=this.renderMethodControl(e),r=this.renderDimensionControl(e),i=t!==E||r!==E;if(this.headerHost.hidden=!i,!i){K(E,this.headerHost);return}K(y`
        <div class="scatter-controls">
          ${t}
          ${r}
        </div>
      `,this.headerHost)}renderTools(){let e=this.projection;if(!e)return;let t=this.viewDimension==="3d"?"Orbit":"Pan",r=Gn(e).length>0;K(y`
        <agys-button
          icon-only
          leading-icon="near_me"
          data-mode="navigate"
          .label=${t}
          .tooltip=${t}
          ?pressed=${this.pointerMode==="navigate"}
          @click=${()=>{this.handlePointerModeChange("navigate")}}
        ></agys-button>
        <agys-button
          icon-only
          leading-icon="crop_square"
          data-mode="box"
          label="Box"
          tooltip="Box"
          ?pressed=${this.pointerMode==="box"}
          @click=${()=>{this.handlePointerModeChange("box")}}
        ></agys-button>
        <span class="scatter-tools-divider" aria-hidden="true"></span>
        ${r?y`
              <agys-button
                data-action="toggle-trajectories"
                ?pressed=${this.showTrajectories}
                @click=${()=>{this.showTrajectories=!this.showTrajectories,this.renderTools(),this.renderCanvas()}}
              >
                Trajectories
              </agys-button>
            `:E}
        <agys-button
          variant="danger"
          leading-icon="close"
          data-action="clear-selection"
          label="Clear selection"
          ?hidden=${this.selectedIndices.size===0}
          @click=${()=>{let i=this.toolsHost.contains(document.activeElement);this.clearSelection(),i&&this.toolsHost.querySelector('[data-mode="navigate"]')?.focus()}}
        >
          Clear
        </agys-button>
        <agys-button
          data-action="reset-view"
          label="Reset scatter view"
          @click=${()=>{this.resetView()}}
        >
          Reset
        </agys-button>
      `,this.toolsHost)}renderTrajectoryTooltipLine(e){let t=this.trajectoryBySampleIndex.get(e);if(!t)return E;let r=t.timestamps.map(i=>String(i)).join(" -> ");return y`
      <div class="scatter-tooltip-traj">
        Trajectory ${t.trajectoryId}: ${r}
      </div>
    `}renderTooltip(){let e=this.projection,t=this.hoveredIndex??this.externalHoverIndex;if(!e||t===null){this.tooltipHost.hidden=!0,K(E,this.tooltipHost);return}let{width:r,height:i}=this.measureViewportSize(),o=this.normalizedPoints[t],s=this.viewDimension==="3d"?Bi(r,i,this.camera3D)(o.nx,o.ny,o.nz):Fi([o],r,i,this.zoom2D,this.pan2DX,this.pan2DY)[0],a=ur(e),l=[`${a[0]??"X"}: ${o.x.toFixed(Yi)}`,`${a[1]??"Y"}: ${o.y.toFixed(Yi)}`];e.dimensions===3&&l.push(`${a[2]??"Z"}: ${o.z.toFixed(Yi)}`);let c=e.metadata[t]??{},d=[];if(e.clusterIds!==void 0){let b=e.clusterIds[t];b!==void 0&&d.push({key:"cluster",label:"cluster",value:b<0?`${b} (Noise)`:String(b)})}let u=ht(e),p=u!==G&&u!==Y&&Object.prototype.hasOwnProperty.call(c,u)?u:null;if(p!==null){let b=c[p];b!==null&&b!==""&&d.push({key:`meta:${p}`,label:p,value:String(b)})}for(let[b,w]of Object.entries(c)){if(d.length>=Up)break;b===p||w===null||w===""||d.push({key:`meta:${b}`,label:b,value:String(w)})}K(y`
        <div class="scatter-tooltip-title">Sample #${t}</div>
        <div class="scatter-tooltip-coords">${l.join(", ")}</div>
        ${this.renderTrajectoryTooltipLine(t)}
        ${yr(d,b=>b.key,b=>y`
            <div class="scatter-tooltip-row">
              <span class="scatter-tooltip-key">${b.label}:</span>
              <span> ${b.value}</span>
            </div>
          `)}
      `,this.tooltipHost),this.tooltipHost.hidden=!1;let h=Math.max(zt,r-this.tooltipHost.offsetWidth-zt),f=Math.max(zt,i-this.tooltipHost.offsetHeight-zt),g=Math.max(zt,Math.min(h,s.screenX+Hp)),m=Math.max(zt,Math.min(f,s.screenY-Gp));this.tooltipHost.style.left=`${g}px`,this.tooltipHost.style.top=`${m}px`}handleMethodSelect(e){let t=this.projection;!t||t.activeMethod===e||(this.projection={...t,activeMethod:e},this.resetInternalHover(),this.recomputeProjectionGeometry(),this.renderAll(),this.callbacks.onMethodChange(e))}handleDimensionChange(e){!this.projection||this.viewDimension===e||(this.viewDimension=e,this.resetInternalHover(),this.renderHeader(),this.renderTools(),this.renderCanvas(),this.renderTooltip(),this.callbacks.onViewDimensionChange?.(e))}handlePointerModeChange(e){this.pointerMode!==e&&(this.pointerMode=e,this.dragState=null,this.boxRect=null,this.renderTools(),this.renderCanvas())}resetView(){this.zoom2D=1,this.pan2DX=0,this.pan2DY=0,this.camera3D=dr(),this.resetInternalHover(),this.renderCanvas(),this.renderTooltip()}applySelection(e){let t=this.projection?.nSamples??0,r=mn(e,t);if(Xp(r,this.selectedIndices))return!1;this.selectedIndices=r;let i=Array.from(this.selectedIndices).sort((o,s)=>o-s);return this.syncSelectionStatus(),this.renderTools(),this.renderCanvas(),this.callbacks.onSelectionChange(i),!0}observeResize(){typeof ResizeObserver>"u"||(this.resizeObserver=new ResizeObserver(()=>{!this.projection||this.canvasWrap.clientWidth<=0||this.canvasWrap.clientHeight<=0||(this.scheduleCanvasRender(),(this.hoveredIndex!==null||this.externalHoverIndex!==null)&&this.renderTooltip())}),this.resizeObserver.observe(this.canvasWrap))}bindPointerEvents(){let e=this.abortController.signal;this.canvas.addEventListener("wheel",i=>{if(this.projection){if(i.preventDefault(),this.viewDimension==="2d"){let o=i.deltaY<0?pl:hl;this.zoom2D=ji(this.zoom2D*o)}else{let o=i.deltaY<0?hl:pl;this.camera3D={...this.camera3D,distance:Ni(this.camera3D.distance*o)}}(this.resetInternalHover()||this.externalHoverIndex!==null)&&this.renderTooltip(),this.scheduleCanvasRender()}},{passive:!1,signal:e}),this.canvas.addEventListener("pointerdown",i=>{if(i.button!==0||!this.projection)return;this.cancelScheduledHover();let o=this.canvas.getBoundingClientRect(),s=i.clientX-o.left,a=i.clientY-o.top;this.dragState={pointerId:i.pointerId,canvasLeft:o.left,canvasTop:o.top,startClientX:i.clientX,startClientY:i.clientY,startCanvasX:s,startCanvasY:a,lastX:i.clientX,lastY:i.clientY,moved:!1},this.pointerMode==="box"&&(this.boxRect={x1:s,y1:a,x2:s,y2:a});try{this.canvas.setPointerCapture(i.pointerId)}catch{}},{signal:e}),this.canvas.addEventListener("pointermove",i=>{if(this.projection){if(this.dragState&&this.dragState.pointerId===i.pointerId){let o=i.clientX-this.dragState.canvasLeft,s=i.clientY-this.dragState.canvasTop,a=i.clientX-this.dragState.lastX,l=i.clientY-this.dragState.lastY;this.dragState.lastX=i.clientX,this.dragState.lastY=i.clientY,Math.hypot(i.clientX-this.dragState.startClientX,i.clientY-this.dragState.startClientY)>=Bp&&(this.dragState.moved=!0),this.pointerMode==="box"?this.boxRect={x1:this.dragState.startCanvasX,y1:this.dragState.startCanvasY,x2:o,y2:s}:this.viewDimension==="2d"?(this.pan2DX+=a,this.pan2DY+=l):i.shiftKey?this.camera3D={...this.camera3D,panX:this.camera3D.panX+a,panY:this.camera3D.panY+l}:this.camera3D={...this.camera3D,azimuth:this.camera3D.azimuth-a*fl,elevation:$i(this.camera3D.elevation+l*fl)},(this.resetInternalHover()||this.externalHoverIndex!==null)&&this.renderTooltip(),this.scheduleCanvasRender();return}this.scheduleHoverUpdate(i.clientX,i.clientY)}},{signal:e});let t=i=>{if(!this.dragState||this.dragState.pointerId!==i.pointerId)return;let o=this.dragState;this.dragState=null,this.canvas.hasPointerCapture?.(i.pointerId)&&this.canvas.releasePointerCapture(i.pointerId);let s=i.clientX-o.canvasLeft,a=i.clientY-o.canvasTop;if(this.pointerMode==="box"&&this.boxRect){let l={x1:this.boxRect.x1,y1:this.boxRect.y1,x2:s,y2:a};if(this.boxRect=null,o.moved&&Math.abs(l.x2-l.x1)>=hr&&Math.abs(l.y2-l.y1)>=hr){let{width:c,height:d}=this.measureViewportSize();this.ensureProjected(c,d);let u=Math.min(l.x1,l.x2),p=Math.max(l.x1,l.x2),h=Math.min(l.y1,l.y2),f=Math.max(l.y1,l.y2),g=new Set(i.shiftKey?this.selectedIndices:[]),m=!i.shiftKey;m&&(this.pointerMode="navigate");for(let b of this.projectedPoints)b.screenX>=u&&b.screenX<=p&&b.screenY>=h&&b.screenY<=f&&g.add(b.index);this.applySelection(g)||(m&&this.renderTools(),this.renderCanvas());return}if(!o.moved&&this.handleCanvasClick(s,a,i.shiftKey||i.metaKey||i.ctrlKey))return;this.renderCanvas();return}o.moved||this.handleCanvasClick(s,a,i.shiftKey||i.metaKey||i.ctrlKey)},r=i=>{if(!this.dragState||this.dragState.pointerId!==i.pointerId)return;let o=this.boxRect!==null;this.dragState=null,this.boxRect=null,this.canvas.hasPointerCapture?.(i.pointerId)&&this.canvas.releasePointerCapture(i.pointerId),o&&this.renderCanvas()};this.canvas.addEventListener("pointerup",t,{signal:e}),this.canvas.addEventListener("pointercancel",r,{signal:e}),this.canvas.addEventListener("lostpointercapture",r,{signal:e}),this.canvas.addEventListener("dblclick",()=>{this.projection&&this.resetView()},{signal:e}),this.canvas.addEventListener("pointerleave",()=>{this.clearInternalHover()},{signal:e})}resetInternalHover(){return this.cancelScheduledHover(),this.hoveredIndex===null?!1:(this.hoveredIndex=null,this.callbacks.onHoverChange(null),!0)}clearInternalHover(){this.resetInternalHover()&&(this.renderTooltip(),this.renderCanvas())}updateInternalHover(e,t){let{width:r,height:i}=this.measureViewportSize();this.ensureProjected(r,i);let o=zi(this.projectedPoints,e,t),s=o?o.index:null;s!==this.hoveredIndex&&(this.hoveredIndex=s,this.renderTooltip(),this.renderCanvas(),this.callbacks.onHoverChange(s))}scheduleHoverUpdate(e,t){if(this.pendingHoverClient={x:e,y:t},this.scheduledHoverFrameId===null){if(typeof requestAnimationFrame>"u"){this.flushScheduledHover();return}this.scheduledHoverFrameId=requestAnimationFrame(()=>{this.scheduledHoverFrameId=null,this.flushScheduledHover()})}}flushScheduledHover(){let e=this.pendingHoverClient;if(this.pendingHoverClient=null,!e||!this.projection||this.dragState!==null)return;let t=this.canvas.getBoundingClientRect();this.updateInternalHover(e.x-t.left,e.y-t.top)}cancelScheduledHover(){this.scheduledHoverFrameId!==null&&typeof cancelAnimationFrame<"u"&&cancelAnimationFrame(this.scheduledHoverFrameId),this.scheduledHoverFrameId=null,this.pendingHoverClient=null}handleCanvasClick(e,t,r){let{width:i,height:o}=this.measureViewportSize();this.ensureProjected(i,o);let s=zi(this.projectedPoints,e,t);if(s){let a=new Set(r?this.selectedIndices:[]);return r?a.has(s.index)?a.delete(s.index):a.add(s.index):this.selectedIndices.size===1&&this.selectedIndices.has(s.index)?a.clear():a.add(s.index),this.applySelection(a)}return!r&&this.selectedIndices.size>0?this.applySelection([]):!1}measureViewportSize(){let e=this.canvasWrap.getBoundingClientRect();return{width:e.width>0?e.width:Pp,height:e.height>0?e.height:Tp}}ensureProjected(e,t){let r=this.projection;if(!r)return;let i=this.viewDimension==="3d"?`${this.geometryRevision}|3d|${e}|${t}|${this.camera3D.azimuth}|${this.camera3D.elevation}|${this.camera3D.distance}|${this.camera3D.panX}|${this.camera3D.panY}`:`${this.geometryRevision}|2d|${e}|${t}|${this.zoom2D}|${this.pan2DX}|${this.pan2DY}`;if(this.pointProjectionKey!==i&&(this.pointProjectionKey=i,this.projectedPoints=this.viewDimension==="3d"?Wa(this.normalizedPoints,e,t,this.camera3D):Fi(this.normalizedPoints,e,t,this.zoom2D,this.pan2DX,this.pan2DY)),!this.showTrajectories){this.projectedTrajectories=[],this.trajectoryProjectionKey=null;return}if(this.trajectoryProjectionKey!==i){this.trajectoryProjectionKey=i;let o=Gn(r);this.projectedTrajectories=this.viewDimension==="3d"?il(o,r.dimensions,this.scatterBounds,e,t,this.camera3D):rl(o,this.scatterBounds,e,t,this.zoom2D,this.pan2DX,this.pan2DY)}}scheduleCanvasRender(){if(this.scheduledFrameId===null){if(typeof requestAnimationFrame>"u"){this.renderCanvas();return}this.scheduledFrameId=requestAnimationFrame(()=>{this.scheduledFrameId=null,this.renderCanvas()})}}cancelScheduledRender(){this.scheduledFrameId!==null&&typeof cancelAnimationFrame<"u"&&cancelAnimationFrame(this.scheduledFrameId),this.scheduledFrameId=null}renderCanvas(){this.cancelScheduledRender();let e=this.projection;if(!e)return;let{width:t,height:r}=this.measureViewportSize(),i=typeof window<"u"&&window.devicePixelRatio>0?window.devicePixelRatio:1,o=Math.round(t*i),s=Math.round(r*i);this.canvas.width!==o&&(this.canvas.width=o),this.canvas.height!==s&&(this.canvas.height=s),this.ensureProjected(t,r);let a=this.ctx;a&&(a.save(),a.scale(i,i),a.fillStyle=this.theme.canvasBg,a.fillRect(0,0,t,r),this.viewDimension==="3d"?this.drawAxes3D(a,e,t,r):this.drawAxes2D(a,e,t,r),this.drawTrajectories(a),this.drawPoints(a),this.drawSelectionBox(a),a.restore())}drawAxes2D(e,t,r,i){let o=r/2+this.pan2DX,s=i/2+this.pan2DY;e.strokeStyle=this.theme.axisStroke,e.lineWidth=1,e.beginPath(),e.moveTo(0,s),e.lineTo(r,s),e.moveTo(o,0),e.lineTo(o,i),e.stroke();let a=ur(t);e.fillStyle=this.theme.inkSoft,e.font=`${dl}px ${this.theme.fontMono}`,a[0]!==void 0&&(e.textAlign="right",e.fillText(pr(a[0],t.activeMethod,t.explainedVarianceRatio,0),r-Ui,s-Ui)),a[1]!==void 0&&(e.textAlign="left",e.fillText(pr(a[1],t.activeMethod,t.explainedVarianceRatio,1),o+Ui,zp))}drawAxes3D(e,t,r,i){let o=Bi(r,i,this.camera3D),s=o(0,0,0),a=[o(1,0,0),o(0,1,0),o(0,0,1)];e.strokeStyle=this.theme.axisStroke,e.lineWidth=1,e.beginPath();for(let c of a)e.moveTo(s.screenX,s.screenY),e.lineTo(c.screenX,c.screenY);e.stroke();let l=ur(t);e.fillStyle=this.theme.inkSoft,e.font=`${dl}px ${this.theme.fontMono}`,e.textAlign="left";for(let c=0;c<a.length;c++){let d=l[c];d!==void 0&&e.fillText(pr(d,t.activeMethod,t.explainedVarianceRatio,c),a[c].screenX+ul,a[c].screenY-ul)}}drawTrajectories(e){if(!this.showTrajectories||this.projectedTrajectories.length===0)return;let t=this.hoveredIndex??this.externalHoverIndex,r=t!==null?this.trajectoryBySampleIndex.get(t)?.trajectoryId??null:null,i=this.selectedIndices.size>0;e.save();let o=null,s=(a,l)=>{let c=i&&a.indices.some(u=>this.selectedIndices.has(u)),d=l?this.theme.accent:this.theme.inkSoft;e.globalAlpha=l?1:i&&!c?$p:Np,e.strokeStyle=d,e.fillStyle=d,e.lineWidth=l?jp:Op,e.beginPath(),e.moveTo(a.vertices[0].x,a.vertices[0].y);for(let u=1;u<a.vertices.length;u++)e.lineTo(a.vertices[u].x,a.vertices[u].y);if(e.stroke(),a.arrows.length>0){e.beginPath();for(let u of a.arrows)e.moveTo(u.tip.x,u.tip.y),e.lineTo(u.leftWing.x,u.leftWing.y),e.lineTo(u.rightWing.x,u.rightWing.y),e.closePath();e.fill()}};for(let a of this.projectedTrajectories)if(!(a.vertices.length<2)){if(a.trajectoryId===r){o=a;continue}s(a,!1)}o!==null&&s(o,!0),e.restore()}drawPoints(e){let t=this.colorEncoding;if(!t||this.projectedPoints.length===0)return;let r=this.hoveredIndex??this.externalHoverIndex,i=this.showTrajectories&&r!==null?this.trajectoryBySampleIndex.get(r):void 0,o=i!==void 0?new Set(i.indices):null,s=this.selectedIndices.size>0,a=cr(this.projectedPoints.length),l=Ap*(a/Oi),c=[],d=null;if(e.save(),e.globalAlpha=s?kp:1,e.strokeStyle=this.theme.canvasBg,e.lineWidth=l,this.viewDimension==="2d"){let u=new Map;for(let p of this.projectedPoints){if(p.index===r){d=p;continue}if(this.selectedIndices.has(p.index)||o?.has(p.index)){c.push(p);continue}let h=t.sampleColors[p.index]??this.theme.noiseColor,f=u.get(h);f===void 0?u.set(h,[p]):f.push(p)}for(let[p,h]of u){e.fillStyle=p,e.beginPath();for(let f of h)e.moveTo(f.screenX+a,f.screenY),e.arc(f.screenX,f.screenY,a,0,fr);e.fill(),e.stroke()}}else{let u="";for(let p of this.projectedPoints){if(p.index===r){d=p;continue}if(this.selectedIndices.has(p.index)||o?.has(p.index)){c.push(p);continue}let h=t.sampleColors[p.index]??this.theme.noiseColor;h!==u&&(e.fillStyle=h,u=h);let f=a*p.radiusScale;e.beginPath(),e.arc(p.screenX,p.screenY,f,0,fr),e.fill(),e.stroke()}}if(c.length>0||d!==null){e.globalAlpha=1;for(let u of c){let p=this.selectedIndices.has(u.index),h=Math.max(a*Ip,Rp)*u.radiusScale;e.fillStyle=t.sampleColors[u.index]??this.theme.noiseColor,e.strokeStyle=p?this.theme.ink:this.theme.canvasBg,e.lineWidth=p?cl:l,e.beginPath(),e.arc(u.screenX,u.screenY,h,0,fr),e.fill(),e.stroke()}if(d!==null){let u=Math.max(a*Mp,_p)*d.radiusScale;e.fillStyle=t.sampleColors[d.index]??this.theme.noiseColor,e.strokeStyle=this.theme.ink,e.lineWidth=cl,e.beginPath(),e.arc(d.screenX,d.screenY,u,0,fr),e.fill(),e.stroke()}}e.restore()}drawSelectionBox(e){if(!this.boxRect||!this.dragState?.moved)return;let t=Math.min(this.boxRect.x1,this.boxRect.x2),r=Math.min(this.boxRect.y1,this.boxRect.y2),i=Math.abs(this.boxRect.x2-this.boxRect.x1),o=Math.abs(this.boxRect.y2-this.boxRect.y1);i<hr||o<hr||(e.save(),e.fillStyle=this.theme.accentFill,e.fillRect(t,r,i,o),e.strokeStyle=this.theme.accent,e.lineWidth=Vp,e.setLineDash(Kp),e.strokeRect(t,r,i,o),e.restore())}};var eh=new Map,th={layers:[],legendVisibility:eh,projection:null};function nh(n,e){if(n===null)return;let t=n.dimensions===3&&e==="2d"?2:n.dimensions,r=n.activeMethod===Nt(n)&&t===n.dimensions,i=[];if(n.activeMethod===H&&n.explainedVarianceRatio!==void 0){let o=n.explainedVarianceRatio.slice(0,t),s=o.reduce((a,l)=>a+l,0);Number.isFinite(s)&&s>0&&i.push({key:"pca_cumulative_variance",label:`PCA ${o.length}D Explained Var`,value:`${(s*100).toFixed(1)}%`})}return Ll(n.diagnostics,{includeProjected:r,extraChips:i})}function El(n){let e=nh(n.projection,n.viewDimension),t=e!==void 0&&n.projection!==null?se(n.projection,n.conversationId):null,r=Ta(n.layers,n.legendVisibility),i=r===void 0?void 0:{headline:Ia(r),model:r},o=r===void 0?null:`${n.conversationId??""}\0${r.groupKey}`;return{...e===void 0?{}:{diagnostics:e},diagnosticsKey:t,...i===void 0?{}:{supervised:i},supervisedKey:o,hasContent:e!==void 0||i!==void 0}}var rh=0,mr=class{constructor(e,t={}){this.host=e;this.callbacks=t;this.renderSection()}host;callbacks;idPrefix=`diagnostics-section-${rh++}`;model=El(th);expandedDiagnosticsKeys=new Set;supervisedDisclosures=new Map;seenContentKeys=new Set;update(e){this.model=El(e);let t=new Set,r=new Set,i=`${e.conversationId??""}\0`;for(let a of Pa(e.layers)){let l=`${i}${a}`;t.add(l),r.add(`sup\0${l}`)}for(let a of this.supervisedDisclosures.keys())t.has(a)||this.supervisedDisclosures.delete(a);let o=new Set(e.loadedProjectionKeys);e.projection!==null&&o.add(se(e.projection,e.conversationId));for(let a of o)r.add(`proj\0${a}`);for(let a of this.expandedDiagnosticsKeys)o.has(a)||this.expandedDiagnosticsKeys.delete(a);let s=[];this.model.diagnosticsKey!==null&&s.push(`proj\0${this.model.diagnosticsKey}`),this.model.supervisedKey!==null&&s.push(`sup\0${this.model.supervisedKey}`),er(this.seenContentKeys,r,s)&&(this.host.collapsed=!1),this.renderSection()}destroy(){K(E,this.host),this.host.hidden=!0}getSupervisedDisclosure(){let e=this.model.supervisedKey;return e===null?{valExpanded:!1,perClassExpanded:!1}:this.supervisedDisclosures.get(e)??{valExpanded:!1,perClassExpanded:!1}}handleToggleDiagnostics=()=>{let e=this.model.diagnosticsKey;e!==null&&(this.expandedDiagnosticsKeys.has(e)?this.expandedDiagnosticsKeys.delete(e):this.expandedDiagnosticsKeys.add(e),this.renderSection())};handleToggleValidation=()=>{let e=this.model.supervisedKey;if(e===null)return;let t=this.getSupervisedDisclosure();this.supervisedDisclosures.set(e,{...t,valExpanded:!t.valExpanded}),this.renderSection()};handleTogglePerClass=()=>{let e=this.model.supervisedKey;if(e===null)return;let t=this.getSupervisedDisclosure();this.supervisedDisclosures.set(e,{...t,perClassExpanded:!t.perClassExpanded}),this.renderSection()};renderDiagnosticsCard(e){let{kind:t,bodyId:r,headline:i,isWarning:o,expanded:s,onToggle:a,body:l}=e,c=s?"expand_more":"chevron_right";return y`
      <div class="overview-diagnostics" data-kind=${t}>
        <button
          type="button"
          class="overview-diagnostics-toggle"
          ?data-warning=${!!o}
          aria-expanded=${s?"true":"false"}
          aria-controls=${r}
          @click=${a}
        >
          ${o?y`<agys-icon name="warning"></agys-icon>`:E}
          <span class="overview-diagnostics-headline">${i}</span>
          <agys-icon
            class="overview-diagnostics-chevron"
            name=${c}
          ></agys-icon>
        </button>
        <div
          id=${r}
          class="overview-diagnostics-body"
          ?hidden=${!s}
        >
          ${l}
        </div>
      </div>
    `}renderEmbeddingDiagnostics(e){if(e===void 0)return E;let t=this.model.diagnosticsKey!==null&&this.expandedDiagnosticsKeys.has(this.model.diagnosticsKey);return this.renderDiagnosticsCard({kind:"embedding",bodyId:`${this.idPrefix}-diag-body`,headline:e.text,isWarning:e.warning!==null,expanded:t,onToggle:this.handleToggleDiagnostics,body:Sl(e)})}renderSupervisedValidation(e){if(e===void 0)return E;let{headline:t,model:r}=e,{valExpanded:i,perClassExpanded:o}=this.getSupervisedDisclosure();return this.renderDiagnosticsCard({kind:"supervised",bodyId:`${this.idPrefix}-val-body`,headline:t.text,isWarning:t.isWarning,expanded:i,onToggle:this.handleToggleValidation,body:Ma(r,{perClassExpanded:o,onTogglePerClass:this.handleTogglePerClass,onSelectRasterRole:this.callbacks.onSelectRasterRole})})}renderSection(){let{diagnostics:e,supervised:t}=this.model;if(this.host.hidden=!this.model.hasContent,!this.model.hasContent){K(E,this.host);return}K(y`
        ${this.renderEmbeddingDiagnostics(e)}
        ${this.renderSupervisedValidation(t)}
      `,this.host)}};var ih=`.${Ro}`,oh=`.${Ar}`,sh=`.${_o}`,wl="Google Maps",xl="Failed to load Google Maps satellite basemap tiles.",qi=1e3,ah=300*qi,lh=720*60*qi,ch=1e3,dh=6e4,uh="https://maps.gstatic.com/mapfiles/api-3/images/GoogleMaps_Logo_WithDarkOutline1.svg",br="labelsPane";function ph(){let n=F("div","google-maps-logo"),e=document.createElement("img");return e.className="google-maps-logo-img",e.src=uh,e.alt=wl,n.appendChild(e),n}function hh(n,e){let t=n.getBounds(),r=n.getZoom(),i=t.getNorth(),o=t.getSouth(),s=t.getEast(),a=t.getWest();if(!Number.isFinite(r)||!Number.isFinite(i)||!Number.isFinite(o)||!Number.isFinite(s)||!Number.isFinite(a))return null;let l=q(i),c=q(o),d=s-a;if(c>l||d<0)return null;let u=Math.max(Ct,Math.min(Mo,Math.round(r))),p=Ce(a),h=Ce(s),f=d>0&&p===pe?Ee:p,g=d>0&&h===Ee?pe:h,m=d>=ae||d>pe&&f===g,b=m?Ee:f,w=m?pe:g,P=new URLSearchParams({session:e,zoom:String(u),north:String(l),south:String(c),east:String(w),west:String(b)});return`${sh}?${P.toString()}`}function fh(){let n=window.__ANTIGRAVITY_SIDECAR_CONFIG__;if(R(n)){let r=I(n.token);if(r!==void 0)return r}let t=I(window.__ANTIGRAVITY_SIDECAR_SEARCH__)??window.location.search;return I(new URLSearchParams(t).get("token"))}function Cl(n){let e=fh(),t=new URLSearchParams(e!==void 0?{session:n,token:e}:{session:n});return`${oh}?z={z}&x={x}&y={y}&${t.toString()}`}function yh(n){if(!n)return null;try{let e=new URL(n,"http://localhost/");return e.pathname.endsWith(Ar)?e.searchParams.get("session"):null}catch{return null}}function gh(n,e){let t=Number(n)*qi-ah;return Number.isFinite(t)&&t>e?t:e+lh}async function mh(n){let e=await n.text().catch(()=>"");return Gs(e)??`HTTP ${n.status}`}var bn=class{constructor(e,t="satellite"){this.onError=e;this.mode=t}onError;mode;cachedSession=null;inFlightSession=null;abortControllers=new Set;attributionAbortController=null;attributionReqSeq=0;detachSeq=0;dynamicAttribution="";mounted=null;pendingMap=null;failureCount=0;nextRetryAtMs=0;ensureMounted(e,t){if(this.mounted?.map===t)return;if(this.mounted&&this.detach(),this.cachedSession&&Date.now()<this.cachedSession.expiresAtMs){this.mountWithSession(e,t,this.cachedSession.session);return}if(this.pendingMap===t||Date.now()<this.nextRetryAtMs)return;this.pendingMap=t;let r=this.detachSeq;this.getSession().then(i=>{this.pendingMap!==t||this.detachSeq!==r||(this.pendingMap=null,this.mountWithSession(e,t,i))}).catch(i=>{this.pendingMap!==t||this.detachSeq!==r||(this.pendingMap=null,this.onError(me(i).trim()||xl))})}detach(){this.detachSeq++,this.attributionReqSeq++,this.pendingMap=null,this.attributionAbortController?.abort(),this.attributionAbortController=null;for(let t of this.abortControllers)t.abort();this.abortControllers.clear(),this.inFlightSession=null;let e=this.mounted;e&&(this.dynamicAttribution&&e.map.attributionControl&&e.map.attributionControl.removeAttribution(this.dynamicAttribution),e.map.off?.("moveend",e.onMoveEnd),e.logoControl?.remove(),e.map.removeLayer(e.layer),this.mounted=null),this.dynamicAttribution=""}mountWithSession(e,t,r){let i=this.mode==="labels",o=e.tileLayer(Cl(r),{attribution:wl,maxZoom:Qe,...i?{pane:br}:{}}).addTo(t);i||o.bringToBack?.();let s=null;i||(s=e.control({position:"bottomright"}),s.onAdd=()=>ph(),s.addTo(t));let a=()=>{this.refreshAttribution()},l={map:t,layer:o,logoControl:s,onMoveEnd:a,activeSession:r,errorInFlight:!1,sessionRefreshed:!1};this.mounted=l,this.dynamicAttribution="",t.on("moveend",a),o.on("tileerror",c=>{this.handleTileError(l,c?.tile?.src)}),this.refreshAttribution()}applySession(e,t){e.activeSession=t,e.layer.setUrl?.(Cl(t))}invalidateCachedSession(e){this.cachedSession?.session===e&&(this.cachedSession=null)}async getSession(){if(this.cachedSession&&Date.now()<this.cachedSession.expiresAtMs)return this.cachedSession.session;if(this.inFlightSession)return this.inFlightSession;let e=this.createSession();this.inFlightSession=e;try{return await e}finally{this.inFlightSession===e&&(this.inFlightSession=null)}}async createSession(){let e=this.detachSeq;try{let t=await this.fetchUpstream(ih,{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({mapType:"satellite",language:"en-US",region:"US",...this.mode==="labels"?{layerTypes:["layerRoadmap"],overlay:!0}:{}})});if(!t.ok){let a=await mh(t);throw new Error(`Google Map Tiles session failed (${t.status}): ${a}`)}let r=await t.json().catch(()=>null),i=R(r)?r:null,o=i?I(i.session):void 0;if(!i||o===void 0)throw new Error("Google Map Tiles session response did not include a session token.");let s=Date.now();return this.cachedSession={session:o,expiresAtMs:gh(i.expiry,s)},this.failureCount=0,this.nextRetryAtMs=0,o}catch(t){if(this.detachSeq===e){let r=Math.min(dh,ch*2**this.failureCount);this.failureCount++,this.nextRetryAtMs=Date.now()+r}throw t}}async fetchUpstream(e,t,r){let i=new AbortController,o=!1;this.abortControllers.add(i);let s=()=>{i.abort()};r?.aborted?i.abort():r?.addEventListener("abort",s,{once:!0});let a=setTimeout(()=>{o=!0,i.abort()},Dr);try{return await Ve(e,{...t,signal:i.signal})}catch(l){throw o?new Error(`Google Map Tiles API request timed out after ${Dr}ms`):new Error(`Failed to reach Google Map Tiles API: ${me(l)}`)}finally{clearTimeout(a),r?.removeEventListener("abort",s),this.abortControllers.delete(i)}}async refreshAttribution(){let e=this.mounted,t=e?.map.attributionControl;if(!e||!t||(!this.cachedSession||Date.now()>=this.cachedSession.expiresAtMs)&&Date.now()<this.nextRetryAtMs)return;this.attributionAbortController?.abort();let r=new AbortController;this.attributionAbortController=r;let i=++this.attributionReqSeq,o=()=>i===this.attributionReqSeq&&this.mounted===e;try{let s=await this.getSession();if(!o())return;e.activeSession!==s&&(e.sessionRefreshed=!1,this.applySession(e,s));let a=hh(e.map,s);if(!a)return;let l=await this.fetchUpstream(a,void 0,r.signal);if(!l.ok||!o())return;let c=await l.json().catch(()=>null);if(!o())return;let d=R(c)?I(c.copyright)??"":"",u=d?an(d):"";if(u===this.dynamicAttribution)return;this.dynamicAttribution&&t.removeAttribution(this.dynamicAttribution),u&&t.addAttribution(u),this.dynamicAttribution=u}catch{}finally{this.attributionAbortController===r&&(this.attributionAbortController=null)}}async handleTileError(e,t){if(this.mounted!==e||e.errorInFlight||e.sessionRefreshed||Date.now()<this.nextRetryAtMs)return;let r=yh(t);if(r!==null&&r!==e.activeSession)return;let i=e.activeSession;e.errorInFlight=!0;try{this.invalidateCachedSession(i);let o=await this.getSession();if(this.mounted!==e||e.activeSession!==i)return;e.sessionRefreshed=!0,this.applySession(e,o),this.refreshAttribution()}catch(o){this.mounted===e&&e.activeSession===i&&this.onError(me(o).trim()||xl)}finally{e.errorInFlight=!1}}};import{customElement as bh,property as vh}from"lit/decorators";var Gt=class extends V{connectedCallback(){super.connectedCallback(),this.hasAttribute("role")||this.setAttribute("role","group")}render(){return y`<slot></slot>`}};Gt.styles=z`
    :host {
      display: inline-flex;
      flex: none;
      width: fit-content;
      vertical-align: middle;
      border-radius: var(--agys-radius-sm);
    }

    :host([hidden]) {
      display: none;
    }

    :host([size='sm']) {
      --_button-h: 24px;
      --_button-pad: var(--agys-space-2);
      --_button-icon-pad: var(--agys-space-1);
      --_button-icon-size: var(--agys-icon-sm);
    }

    ::slotted(:nth-child(n + 2 of agys-button:not([hidden]))) {
      border-inline-start: 1px solid var(--agys-rule);
      border-start-start-radius: 0;
      border-end-start-radius: 0;
    }

    ::slotted(:nth-last-child(n + 2 of agys-button:not([hidden]))) {
      border-start-end-radius: 0;
      border-end-end-radius: 0;
    }

    /* Keeps a focus ring above the next button. */
    ::slotted(agys-button:focus-within) {
      position: relative;
      z-index: 1;
    }
  `,x([vh({type:String,reflect:!0})],Gt.prototype,"size",2),Gt=x([bh("agys-button-group")],Gt);import{customElement as Sh,property as Pl}from"lit/decorators";var Lh=4,qe=8,Eh='button:not(:disabled), input:not(:disabled):not([type="hidden"]), select:not(:disabled), textarea:not(:disabled), a[href], agys-button:not([disabled]), agys-segment:not([disabled]), [tabindex]:not([tabindex="-1"])',xh="agys-popover-dismiss";function We(n){return n===void 0?"auto":`${Math.round(n)}px`}function Ch(n,e,t,r=Lh){let i=n.top+n.bottom<=t,o=n.left+n.right<=e,s=Math.max((i?n.bottom:t-n.top)+r,qe),a=Math.max(o?n.left:e-n.right,qe);return{top:i?s:void 0,bottom:i?void 0:s,left:o?a:void 0,right:o?void 0:a,roomY:Math.max(0,t-s-qe),roomX:Math.max(0,e-2*qe)}}var vt=class extends V{constructor(){super(...arguments);this.anchor="";this.open=!1;this.repositionRaf=0;this.listenAbort=null;this.onPointerDown=t=>{let r=t.composedPath(),i=this.anchorElement;!r.includes(this)&&!(i&&r.includes(i))&&this.dismiss("outside")};this.onKeyDown=t=>{t.key==="Escape"&&!t.defaultPrevented&&!t.isComposing&&(t.preventDefault(),t.stopPropagation(),this.dismiss("escape"))};this.onViewportChange=()=>{this.repositionRaf||(this.repositionRaf=requestAnimationFrame(()=>{this.repositionRaf=0,this.reposition()}))}}connectedCallback(){super.connectedCallback(),this.setAttribute("popover","manual"),this.hasAttribute("role")||this.setAttribute("role","dialog"),this.open&&this.requestUpdate()}disconnectedCallback(){super.disconnectedCallback(),this.stopListening()}updated(t){if(this.open){if(!this.isConnected)return;this.matches(":popover-open")||this.showPopover(),this.startListening(),this.reposition(),t.has("open")&&this.focusFirst()}else t.get("open")&&this.hide()}render(){return y`<slot></slot>`}get anchorElement(){if(!this.anchor)return null;let t=this.getRootNode();return t instanceof Document||t instanceof ShadowRoot?t.getElementById(this.anchor):null}async focusFirst(){if(!this.matches(":focus-within")){for(let t of this.querySelectorAll(Eh))if(t.checkVisibility()){if(t instanceof V&&!t.hasUpdated&&(await t.updateComplete,!this.open||!this.isConnected||this.matches(":focus-within")||!t.checkVisibility()))return;t.focus();return}}}hide(t=this.matches(":focus-within")){this.stopListening(),this.matches(":popover-open")&&(this.hidePopover(),t&&this.anchorElement?.focus())}dismiss(t){this.open=!1,this.hide(t==="escape"),this.dispatchEvent(new CustomEvent(xh,{bubbles:!0,composed:!0,detail:t}))}reposition(){let t=this.anchorElement;if(!t)return;let r=Ch(t.getBoundingClientRect(),window.innerWidth,window.innerHeight);this.style.setProperty("--agys-popover-room-x",We(r.roomX)),this.style.setProperty("--agys-popover-room-y",We(r.roomY)),this.style.inset=`${We(r.top)} ${We(r.right)} ${We(r.bottom)} ${We(r.left)}`;let i=this.getBoundingClientRect();r.left!==void 0&&i.right>window.innerWidth-qe?(this.style.left="auto",this.style.right=We(qe)):r.right!==void 0&&i.left<qe&&(this.style.right="auto",this.style.left=We(qe))}startListening(){this.listenAbort?.abort(),this.listenAbort=new AbortController;let{signal:t}=this.listenAbort;document.addEventListener("pointerdown",this.onPointerDown,{capture:!0,signal:t}),document.addEventListener("keydown",this.onKeyDown,{capture:!0,signal:t}),window.addEventListener("scroll",this.onViewportChange,{capture:!0,passive:!0,signal:t});for(let r=this.anchorElement;r;r=r instanceof ShadowRoot?r.host:(r instanceof Element?r.assignedSlot:null)??r.parentNode)r instanceof ShadowRoot&&r.addEventListener("scroll",this.onViewportChange,{capture:!0,passive:!0,signal:t});window.addEventListener("resize",this.onViewportChange,{passive:!0,signal:t})}stopListening(){this.repositionRaf&&(cancelAnimationFrame(this.repositionRaf),this.repositionRaf=0),this.listenAbort?.abort(),this.listenAbort=null}};vt.styles=z`
    :host {
      box-sizing: border-box;
      position: fixed;
      inset: auto;
      margin: 0;
      max-width: var(--agys-popover-room-x, none);
      max-height: var(--agys-popover-room-y, none);
      overflow: auto;
      padding: var(--agys-space-2);
      border: none;
      border-radius: var(--agys-radius-md);
      background: var(--agys-paper);
      color: var(--agys-ink);
      font-family: var(--agys-font);
      font-size: 12px;
      box-shadow: var(--agys-lift-2);
    }

    /* Author display rules beat the UA [popover] rule; keep closed popovers hidden. */
    :host(:not(:popover-open)),
    :host([hidden]) {
      display: none !important;
    }

    @media (forced-colors: active) {
      :host {
        outline: 1px solid CanvasText;
      }
    }
  `,x([Pl({type:String})],vt.prototype,"anchor",2),x([Pl({type:Boolean,reflect:!0})],vt.prototype,"open",2),vt=x([Sh("agys-popover")],vt);import{live as Rl}from"lit/directives/live.js";import{repeat as Ji}from"lit/directives/repeat.js";var Tl={steps:[],stepItems:[],activeIndex:0,activeRasterRole:ne},wh=/\((?:[^()]*,\s*)?(\d{4}(?:-\d{2}-\d{2}(?:\.\.\d{4}-\d{2}-\d{2})?)?)\)$/;function Il(n){return`${n.source??""}\0${n.name}`}function Ml(n){let e=wh.exec(n);return Rs(e!==null?e[1]:n)}function Ph(n){let e=new Set;for(let t of n)if(t.label!==void 0){if(e.has(t.label))return!0;e.add(t.label)}return!1}function Th(n,e){return e&&n.epoch!==void 0?Ml(n.epoch):Ml(n.label??n.epoch??n.name)}var vr=class{currentView=Tl;activeSampleSplits=null;get view(){return this.currentView}sync(e,t,r=Kt(e)){if(r.length<2)return this.currentView=Tl,this.activeSampleSplits=null,this.currentView;let i=this.currentView.activeRasterRole,o=r[0].primary.layerRole===ne;o||(i=ne,this.activeSampleSplits=null);let s=new Map,a=new Map;for(let h=0;h<r.length;h++){for(let f of r[h].rasterLayers)s.set(f.name,h);for(let f of r[h].sampleLayers)a.set(f.name,h)}let l=this.retainedIndex(r),c;for(let h=e.length-1;h>=0;h--){let f=e[h],g=s.get(f.name);if(g!==void 0&&t.get(f.name)===!0){l=g,c=f;break}}if(c===void 0)for(let h=e.length-1;h>=0;h--){let f=e[h],g=a.get(f.name);if(g!==void 0&&t.get(f.name)===!0){l=g;break}}if(o&&c!==void 0){let h=gt(c.layerRole),f=r[l];h!==void 0&&(h!==ne||f.rasterLayers.some(g=>g.layerRole===i))&&(i=h)}if(o){let h=r[l];if((c!==void 0||h.sampleLayers.some(g=>t.get(g.name)===!0)||this.activeSampleSplits!==null)&&h.sampleLayers.length>0){let g=new Set(this.activeSampleSplits??this.defaultSampleSplits(r));for(let m of h.sampleLayers){let b=tr(m);t.get(m.name)===!0?g.add(b):g.delete(b)}this.activeSampleSplits=g}}let d=r.map(h=>h.primary),u=Ph(d),p=r.map((h,f)=>({key:Il(h.primary),index:f,label:Th(h.primary,u),title:yn(h,i).name}));return this.currentView={steps:r,stepItems:p,activeIndex:l,activeRasterRole:i},this.currentView}defaultSampleSplits(e){let t=new Set;for(let r of e)for(let i of r.sampleLayers)i.visible!==!1&&t.add(tr(i));return t}retainedIndex(e){let{stepItems:t,activeIndex:r}=this.currentView,i=e.map(a=>Il(a.primary)),s=t.length===i.length&&t.every(a=>i.includes(a.key))?i.indexOf(t[r]?.key??""):-1;return s>=0?s:e.length-1}select(e){let{steps:t,stepItems:r,activeRasterRole:i}=this.currentView;if(t.length<2||!Number.isFinite(e))return;let o=Math.max(0,Math.min(t.length-1,Math.trunc(e)));this.currentView={steps:t,stepItems:r,activeIndex:o,activeRasterRole:i};let s=t[o],a=yn(s,i),l=this.activeSampleSplits??this.defaultSampleSplits(t),c=s.sampleLayers.filter(p=>l.has(tr(p))),d=[a.name,...c.map(p=>p.name)],u=t.flatMap(p=>[...p.rasterLayers.map(h=>h.name),...p.sampleLayers.map(h=>h.name)]);return{selectedNames:d,seriesNames:u}}prev(){let e=this.currentView.steps.length;if(!(e<2))return this.select(vn(this.currentView.activeIndex,e,-1))}next(){let e=this.currentView.steps.length;if(!(e<2))return this.select(vn(this.currentView.activeIndex,e,1))}};function vn(n,e,t){return((n+t)%e+e)%e}var Ih="Area of interest",Mh="No layers loaded",Zi={group:"layers",tile:"grid_on",projection:"scatter_plot"},Rh=0;function Qi(n){return`Visibility options for ${n}`}function _l(n){n.stopPropagation()}var _h=15,kl=24,Al=6,kh=/[ _/-](\d{4}(?:-\d{2}(?:-\d{2})?)?)$/;function Ah(n){if(n.length<_h)return null;let e=-1;if(n.endsWith(")")){let t=n.lastIndexOf(" (");if(t>=Al){let i=n.slice(t+2,-1).replace(/, n=[^)]+$/,"").lastIndexOf(", "),o=i>0?t+2+i:-1;o!==-1&&n.length-o<=kl?e=o:n.length-t<=kl&&(e=t)}}else{let t=kh.exec(n);t&&t.index>=Al&&(e=t.index)}return e===-1?null:[n.slice(0,e),n.slice(e)]}function Sr(n){let e=Ah(n);if(e===null)return y`<span class="layers-label-part">${n}</span>`;let[t,r]=e;return y`<span class="layers-label-part">${t}</span><span
      class="layers-label-tail"
      >${r}</span
    >`}var Lr=class{constructor(e,t){this.host=e;this.callbacks=t;this.renderSection()}host;callbacks;idPrefix=`layers-section-${Rh++}`;model=wi({items:[],groups:[],agentAoi:null});openKey=null;update(e){this.model=wi(e);let t=new Set;for(let r of this.model.rows)r.kind==="group"?t.add(r.group.key):r.kind==="layer"&&t.add(r.row.key);this.openKey!==null&&!t.has(this.openKey)&&(this.openKey=null),this.renderSection()}destroy(){K(E,this.host),this.host.badge=""}togglePopover(e){this.openKey=this.openKey===e?null:e,this.renderSection()}onPopoverDismiss=()=>{this.openKey=null,this.renderSection()};renderSection(){let{rows:e,layerCount:t,agentAoi:r}=this.model;this.host.badge=String(t),K(y`
        ${e.length===0?y`<p class="layers-section-empty">${Mh}</p>`:y`<ul class="layers-section-list">
              ${Ji(e,i=>i.kind==="group"?`group\0${i.group.key}`:i.row.key,(i,o)=>{if(i.kind===Vt)return this.renderProjectionRow(i.row);let s=`${this.idPrefix}-trigger-${o}`;return i.kind==="group"?this.renderGroupRow(i.group,s):this.renderTileRow(i.row,s)})}
            </ul>`}
        ${r?y`<div class="layers-section-reference">
              ${this.renderToggleRow({label:Ih,checked:r.visible,kind:"agent-aoi",labelClass:"layers-section-toggle-label",onChange:i=>this.callbacks.onAgentAoiVisibleChange(i)})}
            </div>`:E}
      `,this.host)}renderProjectionRow(e){let t=e.colorBy;return y`
      <li
        class="layers-section-row"
        data-kind=${Vt}
        ?data-dimmed=${!e.visible}
      >
        <div class="layers-section-row-top">
          ${this.renderToggleRow({label:e.name,checked:e.visible,labelClass:"layers-section-name",icon:Zi.projection,onChange:r=>this.callbacks.onProjectionVisibleChange(e.source,r)})}
          ${t!==void 0&&t.options.length>0?this.renderProjectionColorBy(e.source,e.name,t):E}
        </div>
      </li>
    `}renderProjectionColorBy(e,t,r){let{options:i,value:o}=r,s=i.find(a=>a.value===o)??i[i.length-1];return y`
      <span class="layers-inline-select-wrap">
        <select
          class="layers-inline-select"
          aria-label=${`Color ${t} by`}
          title=${`Color by: ${s.label}`}
          @keydown=${_l}
          @keyup=${_l}
          @change=${a=>{this.callbacks.onProjectionColorByChange(e,va(a))}}
        >
          ${Ji(i,a=>a.value,a=>y`
              <option
                value=${a.value}
                .selected=${Rl(a.value===s.value)}
              >
                ${a.label}
              </option>
            `)}
        </select>
        <agys-icon
          class="layers-inline-select-chevron"
          name="expand_more"
          size="sm"
          aria-hidden="true"
        ></agys-icon>
      </span>
    `}renderGroupRow(e,t){let r=e.key===this.openKey,i=e.visibility!=="none",o=e.epoch;return y`
      <li class="layers-section-group" ?data-dimmed=${!i}>
        <div class="layers-section-row-top">
          ${this.renderVisibilitySplit({key:e.key,title:e.title,shown:i,open:r,triggerId:t,onToggle:()=>{this.callbacks.onGroupVisibleChange(e.key,!i)}})}
          ${this.renderKindIcon(Zi.group)}
          <span class="layers-section-group-name" title=${e.title}
            >${Sr(e.title)}</span
          >
          ${o===void 0?E:this.renderInlineStepper(e,o.view)}
        </div>
        <agys-popover
          class="layers-popover"
          anchor=${t}
          ?open=${r}
          aria-label=${Qi(e.title)}
          @agys-popover-dismiss=${this.onPopoverDismiss}
        >
          <div class="layers-popover-body">
            <div class="layers-popover-opacity">
              <span class="layers-section-tray-label" aria-hidden="true"
                >All Layer Opacity</span
              >
              ${Pi({percent:e.percent,ariaLabel:`All Layer Opacity of ${e.title}`,className:"layers-section-slider",onInput:s=>{this.callbacks.onGroupOpacityChange(e.key,s)},onChange:s=>{this.callbacks.onGroupOpacityCommit(e.key,s)}})}
              <span class="layers-section-opacity">${e.percent}%</span>
            </div>
            <ul class="layers-popover-members">
              ${Ji(e.children,s=>s.key,s=>this.renderMemberRow(s,e.opacity===0))}
            </ul>
          </div>
        </agys-popover>
      </li>
    `}renderInlineStepper(e,t){let r=t.stepItems.length;if(r<2)return E;let i=t.stepItems[t.activeIndex]??t.stepItems[r-1];return y`<div
      class="layers-inline-scrubber"
      role="group"
      aria-label=${`${e.title} epoch`}
    >
      <agys-button
        size="sm"
        variant="ghost"
        icon-only
        data-scrubber-action="prev"
        leading-icon="chevron_left"
        label="Previous epoch"
        tooltip="Previous epoch"
        @click=${()=>{this.callbacks.onSelectEpoch(e.key,vn(t.activeIndex,r,-1))}}
      ></agys-button>
      <span
        class="layers-scrubber-epoch"
        title=${i.label}
        aria-live="polite"
        >${i.label}</span
      >
      <agys-button
        size="sm"
        variant="ghost"
        icon-only
        data-scrubber-action="next"
        leading-icon="chevron_right"
        label="Next epoch"
        tooltip="Next epoch"
        @click=${()=>{this.callbacks.onSelectEpoch(e.key,vn(t.activeIndex,r,1))}}
      ></agys-button>
    </div>`}renderTileRow(e,t){let r=e.key===this.openKey;return y`
      <li
        class="layers-section-row"
        data-kind=${Qn}
        ?data-dimmed=${!e.shown}
      >
        <div class="layers-section-row-top">
          ${this.renderVisibilitySplit({key:e.key,title:e.name,shown:e.shown,open:r,triggerId:t,onToggle:()=>{this.callbacks.onVisibleChange(e.name,!e.shown)}})}
          ${this.renderKindIcon(Zi.tile)}
          <span class="layers-section-name" title=${e.name}
            >${Sr(e.name)}</span
          >
        </div>
        <agys-popover
          class="layers-popover"
          anchor=${t}
          ?open=${r}
          aria-label=${Qi(e.name)}
          @agys-popover-dismiss=${this.onPopoverDismiss}
        >
          <div class="layers-popover-opacity">
            <span class="layers-section-tray-label" aria-hidden="true"
              >Opacity</span
            >
            ${Ti(e,"layers-section-slider",this.callbacks)}
            <span class="layers-section-opacity">${e.percent}%</span>
          </div>
        </agys-popover>
      </li>
    `}renderMemberRow(e,t){return y`
      <li
        class="layers-section-row layers-popover-member"
        data-kind=${Qn}
        ?data-dimmed=${!e.shown||t}
      >
        ${this.renderEyeButton(e.name,e.shown,"ghost",()=>{this.callbacks.onVisibleChange(e.name,!e.shown)})}
        <span class="layers-section-name" title=${e.name}
          >${Sr(e.name)}</span
        >
        ${Ti(e,"layers-section-slider",this.callbacks)}
        <span class="layers-section-opacity">${e.percent}%</span>
      </li>
    `}renderVisibilitySplit({key:e,title:t,shown:r,open:i,triggerId:o,onToggle:s}){return y`<agys-button-group
      size="sm"
      class="layers-visibility-split"
      aria-label=${`Visibility of ${t}`}
    >
      ${this.renderEyeButton(t,r,"secondary",s)}
      <agys-button
        id=${o}
        class="layers-options-trigger"
        icon-only
        leading-icon=${i?"arrow_drop_up":"arrow_drop_down"}
        label=${Qi(t)}
        haspopup="dialog"
        .expanded=${i}
        @click=${()=>{this.togglePopover(e)}}
      ></agys-button>
    </agys-button-group>`}renderEyeButton(e,t,r,i){return y`<agys-button
      class="layers-eye"
      size="sm"
      variant=${r}
      icon-only
      leading-icon=${t?"visibility":"visibility_off"}
      label=${`${t?"Hide":"Show"} ${e}`}
      @click=${i}
    ></agys-button>`}renderEye(e){return y`<agys-icon
      class="layers-section-eye"
      name=${e?"visibility":"visibility_off"}
      size="sm"
    ></agys-icon>`}renderKindIcon(e){return y`<agys-icon
      class="layers-kind-icon"
      name=${e}
      size="sm"
      aria-hidden="true"
    ></agys-icon>`}renderToggleRow({label:e,checked:t,kind:r,labelClass:i,icon:o,onChange:s}){return y`
      <label
        class="layers-section-toggle-row"
        data-kind=${r??E}
        ?data-dimmed=${!t}
      >
        <span class="layers-visibility-split">
          <span class="layers-visibility-toggle">
            <input
              type="checkbox"
              class="layers-section-checkbox"
              aria-label=${o===void 0?E:e}
              .checked=${Rl(t)}
              @change=${a=>{s(ba(a))}}
            />
            ${this.renderEye(t)}
          </span>
          ${o===void 0?E:y`<span class="layers-options-spacer"></span>`}
        </span>
        ${o===void 0?E:this.renderKindIcon(o)}
        <span class=${i} title=${o===void 0?E:e}
          >${o===void 0?e:Sr(e)}</span
        >
      </label>
    `}};import{repeat as Er}from"lit/directives/repeat.js";var Dh="explainer",Oh="color_interpretation",jh="bands",Nh="year",$h="classes",Fh="color",Vh="class_palette",eo="rgb",jl="classification",Kh="continuous",Bh="/",zh=0,Hh=1,Gh=/,\s*n=[\d,]+(?=\)$)/,Uh=/\s*\(n=[\d,]+\)$/,to=[{channel:"R",dotClass:"map-legend-ch-r"},{channel:"G",dotClass:"map-legend-ch-g"},{channel:"B",dotClass:"map-legend-ch-b"}];function Yh(n){let e=n[Dh];if(!R(e))return;let t=I(e[ot]),r=I(e[Oh]);if(!(t===void 0&&r===void 0))return{...t===void 0?{}:{dimensions:t},...r===void 0?{}:{colorInterpretation:r}}}function Dl(n){return to.map((e,t)=>({channel:e.channel,dotClass:e.dotClass,value:n[t]}))}function Xh(n){if(!Array.isArray(n)||n.length===0)return;let e=[];for(let t=0;t<n.length;t++){let r=n[t];if(!R(r))return;let i=de(r[Fh]);if(i===void 0)return;let{codeText:o,name:s}=cn(r,t),a=ri(r[Mt]);e.push({key:`${t}:${o}:${s}`,name:s,...a===void 0?{}:{count:a},color:i})}return e}function Ol(n,e,t){let r=n.visParams?.min??e,i=n.visParams?.max??t,o=Ds(n.visParams?.palette);if(!(r===void 0||i===void 0||!Number.isFinite(r)||!Number.isFinite(i)||r>i||o===void 0))return{kind:Kh,key:Ne(n),title:n.name,gradientCss:o,minText:pt(r),maxText:pt(i)}}function Wh(n){let e=n.metadata;if(n.layerRole===at)return Ol(n,zh,Hh);if(e===void 0)return;let t=e[tt],r=e[Mn],i=Ne(n);if(t===Tt){let s=zn(e[jh]),a=Yh(e),l=n.name;if(r===In){let c=I(e[Nh]);if(c===void 0)return;let d=c.split(Bh).map(p=>p.trim()).filter(p=>p.length>0);if(d.length!==to.length)return;let u=s?.length===1?s[0]:void 0;return{kind:eo,key:i,title:l,...u===void 0?{}:{axis:u},channels:Dl(d),...a===void 0?{}:{explainer:a}}}return s===void 0||s.length!==to.length?void 0:{kind:eo,key:i,title:l,channels:Dl(s),...a===void 0?{}:{explainer:a}}}let o=e[ye];if(o===he){let s=Xh(e[$h]);if(s===void 0)return;let a=n.visParams?.saturationModulated===!0,l=n.visParams?.confidenceMin;return{kind:jl,key:i,title:n.name,classes:s,saturationModulated:a,...l===void 0?{}:{confidenceMin:l}}}if(o===fe)return Ol(n,void 0,void 0)}function qh(n){return n.replace(Gh,"").replace(Uh,"").trimEnd()||n}function Jh(n,e=n.label??n.name){let t=n.visParams?.count,r=t===void 0?e:qh(e),i=de(n.visParams?.strokeColor),o=n.visParams?.fillColor,s=o===Vh,a=s?void 0:de(o);return{key:Ne(n),label:r,...t===void 0?{}:{count:t},...i===void 0?{}:{strokeCss:i},...a===void 0?{}:{fillCss:a},isClassPalette:s}}function Zh(n){let e=[];return n.strokeCss!==void 0&&e.push(`border-color: ${n.strokeCss};`),!n.isClassPalette&&n.fillCss!==void 0&&e.push(`background-color: ${n.fillCss};`),e.join(" ")}function Nl(n,e){let t=[],r=new Set;for(let a=n.length-1;a>=0;a--){let l=n[a];if(oe(l)||!Ge(l,e))continue;r.add(l.source);let c=Wh(l);c!==void 0&&t.push(c)}let i=n.filter(a=>oe(a)&&Ge(a,e)),o=new Map;for(let a of i){let l=a.label??a.name;o.set(l,(o.get(l)??0)+1)}let s=i.map(a=>{let l=t.length>0&&r.size===1&&a.label!==void 0&&a.source!==void 0&&a.source.length>0&&r.has(a.source)&&(o.get(a.label)??0)===1;return Jh(a,l?a.label:a.name)});return{rasterSections:t,sampleItems:s}}function Qh(n){return n===void 0?E:y`
    <div class="map-legend-explainer">
      ${n.dimensions===void 0?E:y`<div>${n.dimensions}</div>`}
      ${n.colorInterpretation===void 0?E:y`<div>${n.colorInterpretation}</div>`}
    </div>
  `}function ef(n){return y`
    <div class="map-legend-channels">
      ${Er(n,e=>e.channel,e=>y`
          <span class="map-legend-channel-chip">
            <span class=${`map-legend-ch-dot ${e.dotClass}`}></span>
            <span class="map-legend-ch-key">${e.channel}</span>
            <span>${e.value}</span>
          </span>
        `)}
    </div>
  `}function tf(n){if(!n.saturationModulated)return E;let e=n.confidenceMin===void 0?"":` (min floor ${pt(n.confidenceMin)})`;return y`
    <div class="map-legend-note">
      Color saturation modulated by model confidence${e}.
    </div>
  `}function nf(n){return n.kind===eo?y`
      <div class="map-legend-section">
        <div class="map-legend-subtitle">
          <span>${n.title}</span>
          ${n.axis===void 0?E:y`<span class="map-legend-axis-badge">${n.axis}</span>`}
        </div>
        ${ef(n.channels)}
        ${Qh(n.explainer)}
      </div>
    `:n.kind===jl?y`
      <div class="map-legend-section">
        <div class="map-legend-subtitle"><span>${n.title}</span></div>
        <div class="map-legend-class-list">
          ${Er(n.classes,e=>e.key,e=>y`
              <div class="map-legend-class-row">
                <span
                  class="map-legend-swatch"
                  style=${`background-color: ${e.color};`}
                ></span>
                <span class="map-legend-item-name">${e.name}</span>
                ${e.count===void 0?E:y`<span class="map-legend-item-count"
                      >n=${ii(e.count)}</span
                    >`}
              </div>
            `)}
        </div>
        ${tf(n)}
      </div>
    `:y`
    <div class="map-legend-section">
      <div class="map-legend-subtitle"><span>${n.title}</span></div>
      <div
        class="map-legend-gradient-bar"
        style=${`background: ${n.gradientCss};`}
      ></div>
      <div class="map-legend-gradient-endpoints">
        <span>${n.minText}</span>
        <span>${n.maxText}</span>
      </div>
    </div>
  `}function $l(n){return n.length===0?E:y`${Er(n,e=>e.key,e=>nf(e))}`}function Fl(n){return n.length===0?E:y`
    <div class="map-legend-section">
      <div class="map-legend-subtitle"><span>Sample overlays</span></div>
      <div class="map-legend-sample-list">
        ${Er(n,e=>e.key,e=>{let t=e.isClassPalette?"map-legend-sample-ring map-legend-sample-ring-categorical":"map-legend-sample-ring";return y`
              <div class="map-legend-sample-row">
                <span
                  class=${t}
                  style=${Zh(e)}
                ></span>
                <span class="map-legend-item-name">${e.label}</span>
                ${e.count===void 0?E:y`<span class="map-legend-item-count"
                      >n=${ii(e.count)}</span
                    >`}
              </div>
            `})}
      </div>
    </div>
  `}var rf=new Map,of={layers:[],legendVisibility:rf,projection:null,pointColorEncoding:null};function sf(n,e,t){let r=vl(e.columnKey),i=n.title.trim(),o=i.length>0?`${i} \xB7 ${r}`:r;if(e.kind==="continuous")return{kind:"continuous",title:o,min:e.min,max:e.max,gradientCss:e.gradientCss};let s=mn(t??[],n.nSamples),a=new Set,l=new Set;if(s.size>0){let c=sl(s,e.sampleCategoryKeys),d=Math.min(e.categories.length,Xi);for(let u=0;u<d;u++){let p=e.categories[u];c.has(p.key)?Gi(s,e.categoryIndices.get(p.key))&&a.add(p.key):l.add(p.key)}}return{kind:"categorical",title:o,categories:e.categories,selectedCategoryKeys:a,dimmedCategoryKeys:l}}function af(n,e){return`${e}layer\0${on(n)??Ne(n)}`}function Vl(n,e){let t=Nl(n.layers,n.legendVisibility),{rasterSections:r,sampleItems:i}=t,o=e!==void 0||r.length>0||i.length>0;return{...e===void 0?{}:{pointLegend:e},rasterSections:r,sampleItems:i,hasContent:o}}var xr=class{constructor(e,t={}){this.host=e;this.callbacks=t;this.renderSection()}host;callbacks;model=Vl(of,void 0);cachedPointLegend=null;seenContentKeys=new Set;update(e){let t=e.projection!==null?se(e.projection,e.conversationId):null,r=new Set(e.loadedProjectionKeys);t!==null&&r.add(t);let i=this.resolvePointLegend(e,t,r);this.model=Vl(e,i);let o=`${e.conversationId??""}\0`,s=new Set([...this.model.rasterSections.map(c=>c.key),...this.model.sampleItems.map(c=>c.key)]),a=new Set,l=new Set;for(let c of e.layers){let d=af(c,o);a.add(d),s.has(Ne(c))&&l.add(d)}for(let c of r)a.add(`proj\0${c}`);t!==null&&this.model.pointLegend!==void 0&&l.add(`proj\0${t}`),er(this.seenContentKeys,a,l)&&(this.host.collapsed=!1),this.renderSection()}destroy(){this.cachedPointLegend=null,K(E,this.host),this.host.hidden=!0}resolvePointLegend(e,t,r){let{projection:i,pointColorEncoding:o}=e;if(i===null||t===null){this.cachedPointLegend!==null&&!r.has(this.cachedPointLegend.datasetKey)&&(this.cachedPointLegend=null);return}if(o===null||o.kind==="uniform"){this.cachedPointLegend?.datasetKey!==t&&(this.cachedPointLegend=null);return}let s=this.cachedPointLegend;if(s!==null&&s.projection===i&&s.datasetKey===t&&s.encoding===o)return s.model;let a=o.kind==="categorical"?i.selectedIndices:void 0;if(s!==null&&s.datasetKey===t&&s.encoding===o&&s.title===i.title&&s.nSamples===i.nSamples&&yt(s.selectedIndices,a))return this.cachedPointLegend={...s,projection:i,selectedIndices:a},s.model;let l=sf(i,o,a);return this.cachedPointLegend={projection:i,datasetKey:t,title:i.title,nSamples:i.nSamples,selectedIndices:a,encoding:o,model:l},l}renderPointLegend(e){return e===void 0?E:y`
      <div class="map-legend-section overview-point-legend">
        <div class="map-legend-subtitle">
          <span>${e.title}</span>
        </div>
        ${e.kind==="continuous"?Wi(e):Wi({kind:"categorical",categories:e.categories,isCategorySelected:t=>e.selectedCategoryKeys.has(t),isCategoryDimmed:t=>e.dimmedCategoryKeys.has(t),onToggleCategory:this.callbacks.onToggleCategorySelection})}
      </div>
    `}renderSection(){let{pointLegend:e,rasterSections:t,sampleItems:r}=this.model;if(this.host.hidden=!this.model.hasContent,!this.model.hasContent){K(E,this.host);return}K(y`
        ${this.renderPointLegend(e)}
        ${$l(t)}
        ${Fl(r)}
      `,this.host)}};var lf=.5,Kl=5,cf=2,df=6.5,uf=4.5,pf=8,hf=5.5,ff=1.25,yf=2.5,gf=.88,mf=.9,bf=.95,vf=.22,Sf=.3;function Lf(n){let e=ve(n),t=1/0,r=-1/0,i=e.type===De?[e.coordinates[0]]:e.coordinates.map(o=>o[0]);for(let o of i)if(o)for(let[s]of o)s<t&&(t=s),s>r&&(r=s);return Number.isFinite(t)&&Number.isFinite(r)&&r-t<=qt?(t+r)/2:void 0}function ro(n){if(n.center!==void 0)return n.center[0];if(n.bounds!==void 0&&n.bounds[2]-n.bounds[0]<=qt)return(n.bounds[0]+n.bounds[2])/2;if(n.aoi!==void 0){let e=Lf(n.aoi);if(e!==void 0)return e}}function io(n,e){let t=ro(n);return t!==void 0?t:e.geoPositions.find(i=>i!==null)?.[0]??0}function no(n,e,t,r,i){return JSON.stringify([n,e.colorBy??Y,t.haloStroke,t.activeStroke,r,i])}var Cr=class{constructor(e={}){this.callbacks=e}callbacks;renderer=null;markers=new Map;markerRadii=new WeakMap;coordsKey="";refLon=null;renderedColorKey="";renderedEncoding=null;lastStyleKey="";theme=null;selectedSet=new Set;hoveredIndex=null;markerHovered=!1;currentProjection=null;currentConversationId="";layerVisible=!0;layerOpacity=Te;lastLeaflet=null;lastMap=null;lastScene=null;reconcile(e,t,r,i,o=""){if(!i){this.clear();return}if(this.setActiveProjection(i,o),this.lastLeaflet=e,this.lastMap=t,this.lastScene=t?r:null,!t||!pn(i)||!this.layerVisible){this.removeMarkers(),this.clearMarkerHover();return}let s=io(r,i),a=se(i,o);if(a!==this.coordsKey){let h=this.coordsKey==="",f=this.hoveredIndex;this.removeMarkers(),h?this.hoveredIndex=f:this.clearMarkerHover(),this.renderer??=e.canvas?.({padding:lf})??null;let g=this.getTheme(),m=this.callbacks.getColorEncoding?.()??null,b=this.callbacks.getFallbackFill?.()??g.activeStroke;this.selectedSet=new Set(i.selectedIndices??[]);for(let w=0;w<i.geoPositions.length;w++){let P=i.geoPositions[w];if(P===null)continue;let M=W(P[0],s),C=P[1],{style:L,radius:_,active:S}=this.computeMarkerVisual(w,g,m,b),v=e.circleMarker([C,M],{...this.renderer?{renderer:this.renderer}:{},interactive:!0,bubblingMouseEvents:!1,radius:_,...L});this.markerRadii.set(v,_);let k=w;v.on("mouseover",()=>{this.setHoveredIndex(k),this.markerHovered=!0,this.callbacks.onHoverChange?.(k)}),v.on("mouseout",()=>{this.hoveredIndex===k&&(this.markerHovered=!1,this.setHoveredIndex(null),this.callbacks.onHoverChange?.(null))}),v.on("click",O=>{let N=this.refLon??s;this.handleMarkerClick(k,{lat:C,lng:W(P[0],N)},O)}),v.addTo(t),S&&v.bringToFront?.(),this.markers.set(k,v)}this.coordsKey=a,this.refLon=s,this.renderedColorKey=no(a,i,g,b,this.layerOpacity),this.renderedEncoding=m,this.lastStyleKey=JSON.stringify([this.renderedColorKey,i.selectedIndices??null]);return}if(s!==this.refLon){let h=this.refLon;for(let[f,g]of this.markers){let m=i.geoPositions[f];if(m===null)continue;let b=W(m[0],s);(h===null||b!==W(m[0],h))&&g.setLatLng?.([m[1],b])}this.refLon=s}let l=this.getTheme(),c=this.callbacks.getColorEncoding?.()??null,d=this.callbacks.getFallbackFill?.()??l.activeStroke,u=no(a,i,l,d,this.layerOpacity),p=JSON.stringify([u,i.selectedIndices??null]);(this.renderedEncoding!==c||p!==this.lastStyleKey)&&this.syncStyles(i,o)}setHoveredIndex(e){if(this.hoveredIndex===e)return;this.markerHovered=!1;let t=this.hoveredIndex;if(this.hoveredIndex=e,!this.currentProjection||this.markers.size===0)return;let r=this.getTheme(),i=this.callbacks.getColorEncoding?.()??null,o=this.callbacks.getFallbackFill?.()??r.activeStroke;if(t!==null){let s=this.markers.get(t);s&&this.applyMarkerStyle(t,s,r,i,o)}if(e!==null){let s=this.markers.get(e);s&&this.applyMarkerStyle(e,s,r,i,o)}}syncStyles(e=this.currentProjection,t=this.currentConversationId){if(e!==null&&this.setActiveProjection(e,t),this.markers.size===0||!e)return;let r=this.getTheme(),i=this.callbacks.getColorEncoding?.()??null,o=this.callbacks.getFallbackFill?.()??r.activeStroke,s=se(e,t),a=no(s,e,r,o,this.layerOpacity),l=this.selectedSet,c=new Set(e.selectedIndices??[]);if(this.selectedSet=c,this.renderedEncoding===i&&this.renderedColorKey===a&&l.size>0&&c.size>0){for(let u of l)if(!c.has(u)){let p=this.markers.get(u);p&&this.applyMarkerStyle(u,p,r,i,o)}for(let u of c)if(!l.has(u)){let p=this.markers.get(u);p&&this.applyMarkerStyle(u,p,r,i,o)}if(this.hoveredIndex!==null){let u=this.markers.get(this.hoveredIndex);u&&this.applyMarkerStyle(this.hoveredIndex,u,r,i,o)}}else{let u=null;for(let[p,h]of this.markers)this.applyMarkerStyle(p,h,r,i,o),this.hoveredIndex===p&&(u=h);u?.bringToFront?.()}this.renderedColorKey=a,this.renderedEncoding=i,this.lastStyleKey=JSON.stringify([a,e.selectedIndices??null])}isLayerVisible(){return this.layerVisible}getLayerOpacity(){return this.layerOpacity}setLayerVisible(e){if(this.layerVisible!==e){if(this.layerVisible=e,!e){this.removeMarkers(),this.clearMarkerHover();return}this.lastLeaflet!==null&&this.lastMap!==null&&this.lastScene!==null&&this.currentProjection!==null&&this.reconcile(this.lastLeaflet,this.lastMap,this.lastScene,this.currentProjection,this.currentConversationId)}}setLayerOpacity(e){if(!Number.isFinite(e))return;let t=Math.max(et,Math.min(Te,e));this.layerOpacity!==t&&(this.layerOpacity=t,this.markers.size>0&&this.syncStyles())}invalidateTheme(){this.theme=null,this.renderedColorKey="",this.renderedEncoding=null,this.lastStyleKey=""}refreshTheme(e=this.currentProjection,t=this.currentConversationId){this.invalidateTheme(),this.syncStyles(e,t)}clear(){this.removeMarkers(),this.clearMarkerHover(),this.currentProjection=null,this.currentConversationId="",this.lastLeaflet=null,this.lastMap=null,this.lastScene=null,this.layerVisible=!0,this.layerOpacity=Te}setActiveProjection(e,t){this.currentProjection!==null&&se(this.currentProjection,this.currentConversationId)!==se(e,t)&&(this.layerVisible=!0,this.layerOpacity=Te),this.currentProjection=e,this.currentConversationId=t}clearMarkerHover(){let e=this.markerHovered;this.markerHovered=!1,this.hoveredIndex=null,e&&this.callbacks.onHoverChange?.(null)}destroy(){this.clear(),this.renderer&&(this.renderer.remove(),this.renderer=null)}removeMarkers(){for(let e of this.markers.values())e.remove?.();this.markers.clear(),this.coordsKey="",this.refLon=null,this.renderedColorKey="",this.renderedEncoding=null,this.lastStyleKey="",this.selectedSet=new Set}handleMarkerClick(e,t,r){if(this.callbacks.consumeMapClick?.(r?.latlng??t))return;let i=this.currentProjection;if(!i)return;let o=r?.originalEvent,s=o?.shiftKey===!0||o?.metaKey===!0||o?.ctrlKey===!0,a=new Set(i.selectedIndices??[]);s?a.has(e)?a.delete(e):a.add(e):a.size===1&&a.has(e)?a.clear():(a.clear(),a.add(e));let l=Array.from(a).sort((d,u)=>d-u),c={...i,selectedIndices:l};this.currentProjection=c,this.syncStyles(c,this.currentConversationId),this.callbacks.onSelectionChange?.(l)}getTheme(){if(this.theme!==null)return this.theme;let e=this.callbacks.getThemeHost?.()??document.body,{background:t,ink:r}=Ke(e);return this.theme={haloStroke:`rgb(${t.r}, ${t.g}, ${t.b})`,activeStroke:`rgb(${r.r}, ${r.g}, ${r.b})`},this.theme}computeMarkerVisual(e,t,r,i){let o=this.hoveredIndex===e,s=this.selectedSet.has(e),a=this.selectedSet.size>0,l=r?.sampleColors[e]??i,c=this.currentProjection?.geoLocatedCount??this.markers.size,d=cr(c,cf,Kl),u=d/Kl,p=d;o?p=Math.max(pf*u,hf):s&&(p=Math.max(df*u,uf));let h=o||s,f=a&&!h,g=h?bf:f?vf:gf,m=h?1:f?Sf:mf;return{active:h,radius:p,style:{fillColor:l,color:h?t.activeStroke:t.haloStroke,weight:h?yf:ff*u,fillOpacity:g*this.layerOpacity,opacity:m*this.layerOpacity}}}applyMarkerStyle(e,t,r,i,o){let{style:s,radius:a,active:l}=this.computeMarkerVisual(e,r,i,o);t.setStyle(s),this.markerRadii.get(t)!==a&&(t.setRadius(a),this.markerRadii.set(t,a)),l&&t.bringToFront?.()}};var Bl="alphaearth-custom-styles";function zl(){if(document.getElementById(Bl))return;let n=document.createElement("style");n.id=Bl,n.textContent=`
    :root {
      --alphaearth-aoi: #00d4ff;
      --alphaearth-aoi-contrast: #ffffff;
      --alphaearth-pill-h: 24px;
      --alphaearth-pill-radius: 999px;
      /* Matches 24px compact layer-row eye toggles and size="sm" buttons (meets WCAG 24px floor). */
      --alphaearth-compact-control-h: 24px;
      --alphaearth-ch-r: #e53935;
      --alphaearth-ch-g: #2e9e4f;
      --alphaearth-ch-b: #2979ff;
      --alphaearth-viridis-0: #440154;
      --alphaearth-viridis-1: #3b528b;
      --alphaearth-viridis-2: #21918c;
      --alphaearth-viridis-3: #5ec962;
      --alphaearth-viridis-4: #fde725;
    }
    :root,
    [data-theme='light'] {
      --alphaearth-cat-0: #2563eb;
      --alphaearth-cat-1: #16a34a;
      --alphaearth-cat-2: #d97706;
      --alphaearth-cat-3: #dc2626;
      --alphaearth-cat-4: #0891b2;
      --alphaearth-cat-5: #9333ea;
      --alphaearth-cat-6: #ea580c;
      --alphaearth-cat-7: #0284c7;
      --alphaearth-cat-8: #db2777;
      --alphaearth-cat-9: #65a30d;
      --alphaearth-cat-noise: #787d85;
    }
    [data-theme='dark'] {
      --alphaearth-cat-0: #60a5fa;
      --alphaearth-cat-1: #4ade80;
      --alphaearth-cat-2: #fbbf24;
      --alphaearth-cat-3: #f87171;
      --alphaearth-cat-4: #22d3ee;
      --alphaearth-cat-5: #c084fc;
      --alphaearth-cat-6: #fb923c;
      --alphaearth-cat-7: #38bdf8;
      --alphaearth-cat-8: #f472b6;
      --alphaearth-cat-9: #a3e635;
      --alphaearth-cat-noise: #8b929c;
    }
    .leaflet-bar.leaflet-control-zoom,
    .leaflet-touch .leaflet-bar.leaflet-control-zoom {
      border: 1px solid var(--agys-card-edge);
      border-radius: var(--agys-radius-md);
      background: var(--agys-card);
      box-shadow: var(--agys-lift-2);
      overflow: hidden;
    }
    .leaflet-bar.leaflet-control-zoom a,
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a {
      display: flex;
      align-items: center;
      justify-content: center;
      width: var(--agys-control-h);
      height: var(--agys-control-h);
      line-height: var(--agys-control-h);
      background: var(--agys-card);
      color: var(--agys-ink);
      border: none;
      border-bottom: 1px solid var(--agys-rule);
      border-radius: 0;
      font-family: var(--agys-font);
      font-size: 15px;
      font-weight: 500;
      text-decoration: none;
      box-sizing: border-box;
      cursor: pointer;
      user-select: none;
    }
    .leaflet-bar.leaflet-control-zoom a:last-child,
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a:last-child {
      border-bottom: none;
    }
    .leaflet-bar.leaflet-control-zoom a:hover:not(.leaflet-disabled),
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a:hover:not(.leaflet-disabled) {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }
    .leaflet-bar.leaflet-control-zoom a:active:not(.leaflet-disabled),
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a:active:not(.leaflet-disabled) {
      background: var(--agys-pressed);
    }
    .leaflet-bar.leaflet-control-zoom a.leaflet-disabled,
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a.leaflet-disabled {
      background: var(--agys-card);
      color: var(--agys-ink-faint);
      cursor: default;
    }
    .leaflet-bar.leaflet-control-zoom a:focus-visible,
    .leaflet-touch .leaflet-bar.leaflet-control-zoom a:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: -2px;
    }
    .leaflet-bottom.leaflet-right {
      left: 0;
      display: grid;
      grid-template-columns: auto minmax(0, 1fr);
      align-items: end;
    }
    .leaflet-bottom.leaflet-right > * {
      grid-column: 1 / -1;
      grid-row: 1;
      justify-self: end;
      float: none;
      margin: 0 var(--agys-space-3) var(--agys-space-3) 0;
    }
    .leaflet-bottom.leaflet-right > .google-maps-logo,
    .google-maps-logo {
      grid-column: 1;
      grid-row: 2;
      justify-self: start;
      /* 12px trailing gap separates the logo from wrapped attribution. */
      margin: 0 var(--agys-space-3) var(--agys-space-1) var(--agys-space-2);
      pointer-events: none;
      user-select: none;
      line-height: 0;
    }
    .leaflet-bottom.leaflet-right > .leaflet-control-attribution {
      grid-column: 2;
      grid-row: 2;
      justify-self: end;
      text-align: right;
      min-width: 0;
      max-width: 100%;
      margin: 0;
    }
    .google-maps-logo-img {
      display: block;
      /* Google Maps brand asset requires 18px height (off the 4px spacing scale). */
      height: 18px;
      width: auto;
    }
    .idle-prompt {
      color: var(--agys-ink-soft);
      font-family: var(--agys-font);
      font-size: 13px;
      line-height: 1.5;
      max-width: 280px;
      text-align: center;
    }
    .leaflet-container {
      width: 100%;
      height: 100%;
      container-type: inline-size;
      background: var(--agys-canvas);
      font-family: var(--agys-font);
    }
    .coord-inspect-popup .leaflet-popup-content-wrapper {
      background: var(--agys-card);
      color: var(--agys-ink);
      border-radius: var(--agys-radius-md);
      box-shadow: var(--agys-lift-2);
      border: 1px solid var(--agys-card-edge);
      font-family: var(--agys-font);
    }
    .coord-inspect-popup .leaflet-popup-tip {
      background: var(--agys-card);
      border: 1px solid var(--agys-card-edge);
      border-top: none;
      border-left: none;
    }
    .coord-inspect-popup .leaflet-popup-content {
      margin: 8px 12px;
    }
    .coord-popup .coord-label {
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 0.5px;
      color: var(--agys-ink-soft);
      margin-bottom: 4px;
    }
    .coord-popup .coord-value {
      font-size: 14px;
      font-weight: 500;
      color: var(--agys-ink);
      font-family: var(--agys-font-mono);
    }
    .aoi-draw-btn[hidden],
    .aoi-selection-divider[hidden] {
      display: none;
    }
    .aoi-draw-btn:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .aoi-overlay,
    .drawn-aoi-overlay,
    .aoi-draft-overlay {
      stroke: var(--alphaearth-aoi);
      stroke-width: 2px;
      fill: var(--alphaearth-aoi);
    }
    .aoi-overlay {
      stroke-dasharray: 6 4;
      fill-opacity: 0.12;
    }
    .drawn-aoi-overlay {
      fill-opacity: 0.1;
    }
    .aoi-draft-overlay {
      stroke-dasharray: 4 4;
      fill-opacity: 0.08;
    }
    .leaflet-container.aoi-drawing,
    .viewer-host.aoi-drawing {
      cursor: crosshair;
    }
    .aoi-vertex-marker {
      stroke: var(--alphaearth-aoi-contrast);
      stroke-width: 2px;
      fill: var(--alphaearth-aoi);
      fill-opacity: 1;
      pointer-events: none;
    }
    .aoi-resize-handle-dot {
      stroke: var(--alphaearth-aoi);
      stroke-width: 2px;
      fill: var(--alphaearth-aoi-contrast);
      fill-opacity: 1;
      pointer-events: none;
    }
    .leaflet-interactive.aoi-resize-handle {
      stroke: none;
      fill: var(--alphaearth-aoi);
      fill-opacity: 0;
      pointer-events: all;
    }
    .leaflet-interactive.aoi-resize-handle-nw,
    .leaflet-interactive.aoi-resize-handle-se {
      cursor: nwse-resize;
    }
    .leaflet-interactive.aoi-resize-handle-ne,
    .leaflet-interactive.aoi-resize-handle-sw {
      cursor: nesw-resize;
    }
    .leaflet-interactive.aoi-resize-handle-n,
    .leaflet-interactive.aoi-resize-handle-s {
      cursor: ns-resize;
    }
    .leaflet-interactive.aoi-resize-handle-e,
    .leaflet-interactive.aoi-resize-handle-w {
      cursor: ew-resize;
    }
    .aoi-resizing .leaflet-interactive.aoi-resize-handle {
      pointer-events: none;
    }
    .aoi-toolbar,
    .scatter-tools {
      margin: 0;
      pointer-events: auto;
      user-select: none;
      display: inline-flex;
      flex-wrap: nowrap;
      align-items: center;
      gap: var(--agys-space-1);
      padding: var(--agys-space-1);
      box-sizing: border-box;
      background: var(--agys-card);
      color: var(--agys-ink);
      border: 1px solid var(--agys-card-edge);
      border-radius: var(--agys-radius-md);
      box-shadow: var(--agys-lift-2);
      font-family: var(--agys-font);
    }
    .aoi-draw-btn {
      display: inline-flex;
      align-items: center;
      gap: var(--agys-space-1);
      height: var(--agys-control-h);
      padding: 0 var(--agys-space-3) 0 var(--agys-space-2);
      background: var(--agys-control);
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 12px;
      font-weight: 500;
      line-height: 1;
      cursor: pointer;
      white-space: nowrap;
    }
    .scatter-tools {
      position: absolute;
      bottom: var(--agys-space-2);
      left: 50%;
      transform: translateX(-50%);
      margin: 0;
      max-width: calc(100% - 2 * var(--agys-space-2));
      flex-wrap: wrap;
      justify-content: center;
    }
    .scatter-tools:empty {
      display: none;
    }
    .aoi-draw-btn:not([aria-pressed='true']):not(.aoi-clear-btn) agys-icon {
      color: var(--agys-ink-soft);
    }
    .aoi-draw-btn:hover {
      background: var(--agys-hover);
    }
    .aoi-draw-btn:active {
      background: var(--agys-pressed);
    }
    .aoi-draw-btn[aria-pressed='true'] {
      background: var(--agys-accent-soft);
      color: var(--agys-accent-ink);
    }
    .aoi-draw-btn[aria-pressed='true']:hover {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 7%);
    }
    .aoi-draw-btn[aria-pressed='true']:active {
      background: color-mix(in srgb, var(--agys-accent-soft), var(--agys-ink) 12%);
    }
    .aoi-mode-group,
    .aoi-selection-group {
      display: inline-flex;
      align-items: center;
      gap: var(--agys-space-1);
    }
    .aoi-mode-group {
      flex-shrink: 0;
    }
    .aoi-selection-group {
      min-width: 0;
      max-width: 100%;
    }
    .aoi-selection-status {
      display: inline-flex;
      align-items: center;
      gap: var(--agys-space-2);
      min-width: 0;
    }
    .aoi-selection-group[data-empty],
    .aoi-selection-status:has(.aoi-selection-text:empty) {
      position: absolute;
      width: 0;
      height: 0;
      overflow: hidden;
      pointer-events: none;
    }
    .aoi-selection-divider,
    .scatter-tools-divider {
      width: 1px;
      height: var(--agys-space-4);
      margin-left: var(--agys-space-1);
      background: var(--agys-rule);
      flex-shrink: 0;
    }
    .aoi-selection-text {
      color: var(--agys-ink-soft);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .aoi-clear-btn {
      flex-shrink: 0;
      background: var(--agys-bad-soft);
      color: var(--agys-bad-ink);
    }
    .aoi-clear-btn:hover {
      background: var(--agys-bad-hover);
    }
    .aoi-clear-btn:active {
      background: var(--agys-bad-pressed);
    }
    .tile-stream-status,
    .scatter-selection-status {
      display: inline-flex;
      align-items: center;
      min-height: var(--alphaearth-pill-h);
      max-width: calc(100% - 2 * var(--agys-space-2));
      box-sizing: border-box;
      background: var(--agys-card);
      color: var(--agys-ink-soft);
      border: 1px solid var(--agys-card-edge);
      border-radius: var(--alphaearth-pill-radius);
      box-shadow: var(--agys-lift-1);
      white-space: nowrap;
      overflow: hidden;
      pointer-events: none;
      opacity: 0;
      transition: opacity 120ms ease;
    }
    .tile-stream-status {
      padding: 0 var(--agys-space-1);
    }
    .leaflet-bottom.leaflet-right > .tile-stream-status {
      position: static;
      grid-column: 1 / -1;
      grid-row: 1;
      justify-self: center;
      margin: 0 var(--agys-space-2) var(--agys-space-2);
      pointer-events: none;
    }
    .tile-stream-status.active,
    .scatter-selection-status.active {
      opacity: 1;
    }
    @media (prefers-reduced-motion: reduce) {
      .tile-stream-status,
      .scatter-selection-status {
        transition: none;
      }
    }
    .leaflet-top.leaflet-right {
      left: 0;
      display: grid;
      grid-template-columns:
        minmax(calc(var(--agys-control-h) + var(--agys-space-3)), 1fr)
        minmax(0, auto)
        minmax(calc(var(--agys-control-h) + var(--agys-space-3)), 1fr);
      align-items: start;
      gap: var(--agys-space-2);
      padding: var(--agys-space-3) var(--agys-space-3) 0;
      box-sizing: border-box;
    }
    .leaflet-top.leaflet-right > * {
      grid-column: 3;
      grid-row: 1;
      justify-self: end;
      float: none;
      clear: none;
      margin: 0;
    }
    .leaflet-top.leaflet-right > .aoi-toolbar {
      grid-column: 2;
      grid-row: 1;
      justify-self: center;
      min-width: 0;
      max-width: 100%;
    }
    @container (max-width: 680px) {
      .leaflet-top.leaflet-right > .aoi-toolbar {
        display: inline-grid;
        grid-template-columns: minmax(0, 1fr);
        justify-items: center;
      }
      .leaflet-top.leaflet-right > .aoi-toolbar .aoi-mode-group {
        min-width: 0;
        max-width: 100%;
        flex-wrap: wrap;
        justify-content: center;
      }
      .leaflet-top.leaflet-right > .aoi-toolbar .aoi-selection-divider {
        display: none;
      }
    }
    @container (max-width: 380px) {
      .leaflet-top.leaflet-right {
        /* Clear the top-left zoom control stack before wrapping the toolbar to row 2. */
        grid-template-rows: minmax(calc(2 * var(--agys-control-h) + var(--agys-space-1)), auto);
      }
      .leaflet-top.leaflet-right > .aoi-toolbar {
        grid-column: 1 / -1;
        grid-row: 2;
      }
    }
    .basemap-control {
      display: flex;
      align-items: center;
      gap: var(--agys-space-1);
      padding: var(--agys-space-1);
      box-sizing: border-box;
      background: var(--agys-card);
      color: var(--agys-ink);
      border: 1px solid var(--agys-card-edge);
      border-radius: var(--agys-radius-md);
      box-shadow: var(--agys-lift-2);
      font-family: var(--agys-font);
    }
    .map-legend-section {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-2);
    }
    .map-legend-section + .map-legend-section {
      padding-top: var(--agys-space-2);
      border-top: 1px solid var(--agys-rule);
    }
    .map-legend-subtitle {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: var(--agys-space-1);
      color: var(--agys-ink-soft);
      font-size: 11px;
      font-weight: 500;
    }
    .map-legend-subtitle > span:first-child {
      min-width: 0;
      overflow-wrap: break-word;
    }
    .map-legend-axis-badge {
      display: inline-flex;
      align-items: center;
      padding: 2px var(--agys-space-2);
      background: var(--agys-accent-soft);
      color: var(--agys-accent-ink);
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .map-legend-channels {
      display: flex;
      flex-wrap: wrap;
      gap: var(--agys-space-1);
    }
    .map-legend-channel-chip {
      display: inline-flex;
      align-items: center;
      gap: var(--agys-space-1);
      padding: 2px var(--agys-space-2);
      background: var(--agys-sunken);
      color: var(--agys-ink);
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
    }
    .map-legend-ch-dot {
      width: var(--agys-space-2);
      height: var(--agys-space-2);
      border-radius: 50%;
      flex-shrink: 0;
    }
    .map-legend-ch-r {
      background: var(--alphaearth-ch-r);
    }
    .map-legend-ch-g {
      background: var(--alphaearth-ch-g);
    }
    .map-legend-ch-b {
      background: var(--alphaearth-ch-b);
    }
    .map-legend-ch-key {
      font-weight: 600;
      color: var(--agys-ink);
    }
    .map-legend-explainer {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      color: var(--agys-ink-soft);
      font-size: 11px;
      line-height: 1.4;
    }
    .map-legend-class-list,
    .map-legend-sample-list {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
    }
    .map-legend-class-row,
    .map-legend-sample-row {
      display: flex;
      flex-wrap: nowrap;
      align-items: center;
      gap: var(--agys-space-2);
      font-size: 12px;
      color: var(--agys-ink);
    }
    .map-legend-swatch {
      width: var(--agys-space-3);
      height: var(--agys-space-3);
      box-sizing: border-box;
      border-radius: var(--agys-radius-sm);
      border: 1px solid var(--agys-rule);
      flex-shrink: 0;
    }
    .map-legend-item-name {
      flex: 1 1 auto;
      min-width: 0;
      overflow-wrap: break-word;
      color: var(--agys-ink);
    }
    .map-legend-item-count {
      color: var(--agys-ink-soft);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .map-legend-note {
      padding: var(--agys-space-1) var(--agys-space-2);
      background: var(--agys-sunken);
      color: var(--agys-ink-soft);
      border-radius: var(--agys-radius-sm);
      font-size: 11px;
      line-height: 1.4;
      font-variant-numeric: tabular-nums;
    }
    .map-legend-gradient-bar {
      width: 100%;
      height: var(--agys-space-3);
      box-sizing: border-box;
      border-radius: var(--agys-radius-sm);
      border: 1px solid var(--agys-rule);
    }
    .map-legend-gradient-endpoints {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--agys-space-2);
      color: var(--agys-ink-soft);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-variant-numeric: tabular-nums;
    }
    .map-legend-sample-ring {
      width: var(--agys-space-3);
      height: var(--agys-space-3);
      border-radius: 50%;
      border: 2px solid var(--agys-ink);
      box-shadow: 0 0 0 1px var(--agys-rule);
      background: var(--agys-control);
      box-sizing: border-box;
      flex-shrink: 0;
    }
    .map-legend-sample-ring-categorical {
      background: conic-gradient(
        var(--alphaearth-ch-r),
        var(--alphaearth-ch-g),
        var(--alphaearth-ch-b),
        var(--alphaearth-ch-r)
      );
    }
    .metrics-per-class-wrap[hidden] {
      display: none;
    }
    .metrics-role-switcher {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--agys-space-1);
      padding: var(--agys-space-1);
      background: var(--agys-sunken);
      border-radius: var(--agys-radius-md);
    }
    .metrics-role-btn {
      flex: 1 1 auto;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: var(--agys-control-h);
      padding: 0 var(--agys-space-2);
      background: transparent;
      color: var(--agys-ink-soft);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 11px;
      font-weight: 500;
      cursor: pointer;
      white-space: nowrap;
    }
    .metrics-role-btn:hover {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }
    .metrics-role-btn:active {
      background: var(--agys-pressed);
    }
    .metrics-role-btn[aria-pressed='true'],
    .metrics-role-btn[aria-pressed='true']:hover {
      background: var(--agys-raised);
      color: var(--agys-ink);
      box-shadow: var(--agys-lift-1);
    }
    .metrics-eval-banner {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      padding: var(--agys-space-2);
      border-radius: var(--agys-radius-sm);
      font-size: 11px;
      line-height: 1.4;
      font-variant-numeric: tabular-nums;
      overflow-wrap: break-word;
    }
    .metrics-eval-held-out {
      background: var(--agys-ok-soft);
      color: var(--agys-ok-ink);
    }
    .metrics-eval-resubstitution {
      background: var(--agys-warn-soft);
      color: var(--agys-warn-ink);
    }
    .metrics-eval-title {
      display: flex;
      align-items: center;
      gap: var(--agys-space-1);
      font-weight: 600;
    }
    .metrics-kpi-grid {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: var(--agys-space-1);
    }
    .metrics-kpi-card {
      display: flex;
      flex-direction: column;
      gap: 2px;
      padding: var(--agys-space-1) var(--agys-space-2);
      background: var(--agys-sunken);
      border-radius: var(--agys-radius-sm);
    }
    .metrics-kpi-label {
      color: var(--agys-ink-soft);
      font-size: 10px;
      font-weight: 500;
    }
    .metrics-kpi-value {
      color: var(--agys-ink);
      font-family: var(--agys-font-mono);
      font-size: 13px;
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }
    .metrics-per-class-toggle {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--agys-space-1);
      width: 100%;
      min-height: var(--agys-control-h);
      padding: 0 var(--agys-space-2);
      background: var(--agys-control);
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 11px;
      font-weight: 500;
      cursor: pointer;
    }
    .metrics-per-class-toggle:hover {
      background: var(--agys-hover);
    }
    .metrics-per-class-toggle:active {
      background: var(--agys-pressed);
    }
    .metrics-table-scroll {
      overflow-x: auto;
    }
    .metrics-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 11px;
      font-variant-numeric: tabular-nums;
    }
    .metrics-table th,
    .metrics-table td {
      padding: var(--agys-space-1);
      text-align: right;
      border-bottom: 1px solid var(--agys-rule);
    }
    .metrics-table th:first-child,
    .metrics-table td:first-child {
      text-align: left;
    }
    .metrics-table th {
      color: var(--agys-ink-soft);
      font-weight: 500;
      white-space: nowrap;
    }
    .metrics-table td {
      color: var(--agys-ink);
      font-family: var(--agys-font-mono);
    }
    .metrics-table td.metrics-class-cell {
      font-family: var(--agys-font);
      max-width: 110px;
      overflow-wrap: break-word;
    }
    .metrics-cm-section {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      padding-top: var(--agys-space-1);
      border-top: 1px solid var(--agys-rule);
    }
    .metrics-cm-caption {
      color: var(--agys-ink-soft);
      font-size: 11px;
      font-weight: 500;
    }
    .metrics-table td.metrics-cm-diag {
      background: var(--agys-accent-soft);
      color: var(--agys-accent-ink);
      font-weight: 600;
    }
    .metrics-role-btn:focus-visible,
    .metrics-per-class-toggle:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .viewer-container {
      flex-direction: column;
    }
    .viewer-workspace {
      flex: 1;
      min-width: 0;
      min-height: 0;
      position: relative;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
    .viewer-container .viewer-host {
      flex: 1;
      min-width: 0;
      min-height: 0;
      position: relative;
      overflow: hidden;
    }
    .viewer-body {
      flex: 1;
      min-width: 0;
      min-height: 0;
      display: flex;
    }
    .viewer-main {
      flex: 1;
      min-width: 0;
      min-height: 0;
      display: flex;
      flex-direction: column;
    }
    [data-theme='light'] .viewer-body agys-sidebar {
      color-scheme: light;
    }
    [data-theme='dark'] .viewer-body agys-sidebar {
      color-scheme: dark;
    }
    .layers-section-list {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      margin: 0;
      padding: 0;
      list-style: none;
    }
    .layers-section-row-top,
    .layers-section-toggle-row {
      display: flex;
      align-items: center;
      gap: var(--agys-space-1);
      min-height: var(--agys-control-h);
      min-width: 0;
    }
    .layers-section-toggle-row {
      border-radius: var(--agys-radius-sm);
      color: var(--agys-ink);
      cursor: pointer;
    }
    .layers-section-row[data-kind='projection'] > .layers-section-row-top {
      flex-wrap: wrap;
    }
    .layers-section-row-top > .layers-section-toggle-row {
      flex: 1 1 164px;
      min-width: 0;
    }
    .layers-section-toggle-row:not(:has(.layers-options-spacer)) {
      gap: var(--agys-space-2);
    }
    .layers-section-toggle-row[data-dimmed]:not(:hover):not(:focus-within),
    .layers-section-row[data-dimmed] > .layers-section-row-top,
    .layers-section-group[data-dimmed] > .layers-section-row-top,
    .layers-popover-member[data-dimmed] > .layers-section-name {
      color: var(--agys-ink-soft);
    }
    .layers-visibility-split {
      flex: none;
      display: inline-flex;
      align-items: center;
    }
    /* Lines a lone 24px eye up with the 24px + 1px + 24px button groups. */
    .layers-options-spacer {
      width: 25px;
    }
    .layers-visibility-toggle {
      position: relative;
      flex: none;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 24px;
      height: 24px;
      border-radius: var(--agys-radius-sm);
      color: var(--agys-ink-soft);
      cursor: pointer;
      user-select: none;
    }
    .layers-visibility-toggle:hover,
    .layers-section-toggle-row:hover .layers-visibility-toggle {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }
    .layers-visibility-toggle:has(.layers-section-checkbox:focus-visible) {
      outline: 2px solid var(--agys-accent);
      outline-offset: 1px;
    }
    .layers-section-checkbox {
      position: absolute;
      width: 1px;
      height: 1px;
      margin: 0;
      padding: 0;
      overflow: hidden;
      clip: rect(0, 0, 0, 0);
      white-space: nowrap;
      border: 0;
      opacity: 0;
    }
    .layers-kind-icon {
      flex: none;
      color: var(--agys-ink-soft);
    }
    .layers-section-name,
    .layers-section-group-name {
      flex: 1 1 auto;
      min-width: 0;
      display: flex;
      align-items: baseline;
      overflow: hidden;
    }
    .layers-label-part {
      flex: 0 1 auto;
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: pre;
    }
    .layers-label-tail {
      flex: none;
      white-space: pre;
    }
    .layers-section-row:not([data-dimmed])
      > .layers-section-row-top
      > .layers-section-name,
    .layers-section-toggle-row:not([data-dimmed]) > .layers-section-name,
    .layers-section-group:not([data-dimmed])
      > .layers-section-row-top
      > .layers-section-group-name,
    .layers-popover-member:not([data-dimmed]) > .layers-section-name {
      font-weight: 600;
    }
    .layers-inline-scrubber {
      flex: none;
      display: inline-flex;
      align-items: center;
      gap: 2px;
    }
    .layers-scrubber-epoch {
      min-width: 32px;
      max-width: 68px;
      overflow: hidden;
      text-overflow: ellipsis;
      text-align: center;
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
    }
    .layers-inline-select-wrap {
      flex: 0 1 clamp(80px, 34%, 132px);
      min-width: 56px;
      margin-inline-start: auto;
      position: relative;
      display: inline-flex;
      align-items: center;
    }
    .layers-inline-select {
      appearance: none;
      width: 100%;
      min-width: 0;
      height: var(--alphaearth-compact-control-h);
      padding: 0 calc(var(--agys-space-1) + var(--agys-icon-sm) + 2px) 0
        var(--agys-space-2);
      box-sizing: border-box;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      background: var(--agys-control);
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 11px;
      font-weight: 500;
      cursor: pointer;
    }
    .layers-inline-select:hover {
      background: var(--agys-hover);
    }
    .layers-inline-select:active {
      background: var(--agys-pressed);
    }
    /* Native popups paint outside our surface, so give them real colors. */
    .layers-inline-select option {
      background-color: var(--agys-card);
      color: var(--agys-ink);
    }
    .layers-inline-select-chevron {
      position: absolute;
      right: var(--agys-space-1);
      color: var(--agys-ink-soft);
      pointer-events: none;
    }
    .layers-inline-select-wrap:hover .layers-inline-select-chevron {
      color: var(--agys-ink);
    }
    .layers-inline-select:focus-visible,
    .layers-section-slider:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 1px;
    }
    .layers-section-tray-label {
      color: var(--agys-ink-soft);
      font-size: 11px;
    }
    .layers-section-slider {
      flex: 1;
      min-width: 0;
      height: var(--agys-control-h);
      margin: 0;
      accent-color: var(--agys-accent);
      cursor: pointer;
    }
    .layers-section-opacity {
      min-width: 32px;
      text-align: end;
      color: var(--agys-ink-soft);
      font: 11px var(--agys-font-mono);
    }
    .layers-section-empty {
      margin: 0;
      color: var(--agys-ink-soft);
      line-height: var(--agys-control-h);
    }
    .layers-popover {
      width: 300px;
    }
    .layers-popover-body {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
    }
    .layers-popover-opacity {
      display: flex;
      align-items: center;
      gap: var(--agys-space-2);
    }
    .layers-popover-members {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      margin: 0;
      padding: var(--agys-space-1) 0 0;
      border-top: 1px solid var(--agys-rule);
      list-style: none;
    }
    .layers-popover-member {
      display: grid;
      grid-template-columns: 24px minmax(0, 2fr) minmax(64px, 1fr) 32px;
      align-items: center;
      gap: var(--agys-space-2);
    }
    .layers-section-reference {
      padding-top: var(--agys-space-1);
      border-top: 1px solid var(--agys-rule);
    }
    .overview-diagnostics {
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
    }
    .overview-diagnostics-body {
      min-width: 0;
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-2);
      padding-top: var(--agys-space-1);
    }
    .overview-diagnostics-body[hidden] {
      display: none;
    }
    .overview-diagnostics-toggle {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--agys-space-1);
      width: 100%;
      min-height: var(--agys-control-h);
      padding: var(--agys-space-1) var(--agys-space-2);
      box-sizing: border-box;
      background: var(--agys-control);
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 11px;
      font-weight: 500;
      font-variant-numeric: tabular-nums;
      text-align: start;
      cursor: pointer;
    }
    .overview-diagnostics-toggle[data-warning] {
      background: var(--agys-warn-soft);
      color: var(--agys-warn-ink);
    }
    .overview-diagnostics-toggle:hover {
      background: var(--agys-hover);
      color: var(--agys-ink);
    }
    .overview-diagnostics-toggle[data-warning]:hover {
      background: var(--agys-warn-hover);
      color: var(--agys-warn-ink);
    }
    .overview-diagnostics-toggle:active {
      background: var(--agys-pressed);
    }
    .overview-diagnostics-toggle[data-warning]:active {
      background: var(--agys-warn-pressed);
    }
    .overview-diagnostics-toggle:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 1px;
    }
    .overview-diagnostics-headline {
      flex: 1 1 auto;
      min-width: 0;
      overflow-wrap: break-word;
    }
    .overview-diagnostics-chevron {
      flex: none;
      color: var(--agys-ink-soft);
    }
    .overview-diagnostics-toggle[data-warning]
      .overview-diagnostics-chevron {
      color: var(--agys-warn-ink);
    }
    .scatter-pane {
      flex: 1;
      min-width: 0;
      min-height: 0;
      position: relative;
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-2);
      background: transparent;
      font-family: var(--agys-font);
      color: var(--agys-ink);
      overflow: hidden;
    }
    .scatter-header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      min-height: var(--agys-control-h);
    }
    .scatter-controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: var(--agys-space-1);
    }
    .scatter-legend-row:focus-visible {
      outline: 2px solid var(--agys-accent);
      outline-offset: 2px;
    }
    .scatter-header[hidden],
    .scatter-tooltip[hidden] {
      display: none;
    }
    .scatter-diagnostics-metrics {
      display: flex;
      flex-wrap: wrap;
      gap: var(--agys-space-1) var(--agys-space-2);
    }
    .scatter-metric-chip {
      display: inline-flex;
      align-items: baseline;
      gap: var(--agys-space-1);
      padding: 2px var(--agys-space-2);
      background: var(--agys-sunken);
      border-radius: var(--agys-radius-sm);
      color: var(--agys-ink-soft);
      font-size: 11px;
    }
    .scatter-metric-value {
      color: var(--agys-ink);
      font-family: var(--agys-font-mono);
      font-variant-numeric: tabular-nums;
      font-weight: 600;
    }
    .scatter-diagnostics-warning {
      display: flex;
      align-items: flex-start;
      gap: var(--agys-space-1);
      padding: var(--agys-space-1) var(--agys-space-2);
      background: var(--agys-warn-soft);
      color: var(--agys-warn-ink);
      border-radius: var(--agys-radius-sm);
      font-size: 11px;
      font-weight: 500;
      line-height: 1.4;
    }
    .scatter-canvas-wrap {
      flex: 1;
      min-width: 0;
      min-height: 0;
      position: relative;
      overflow: hidden;
      border-radius: var(--agys-radius-md);
      background: var(--agys-canvas);
      color: var(--agys-ink);
    }
    .scatter-canvas-el {
      position: absolute;
      top: 0;
      left: 0;
      display: block;
      width: 100%;
      height: 100%;
      background: transparent;
      touch-action: none;
    }
    .scatter-theme-probe {
      position: absolute;
      width: 0;
      height: 0;
      overflow: hidden;
      pointer-events: none;
      background: var(--agys-accent);
      color: var(--agys-ink-soft);
    }
    .scatter-palette-probe {
      background: var(--agys-canvas);
    }
    .scatter-selection-status {
      position: absolute;
      top: var(--agys-space-2);
      left: var(--agys-space-2);
      padding: 0 var(--agys-space-3);
    }
    .scatter-legend-list {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
    }
    .scatter-legend-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: var(--agys-space-2);
      width: 100%;
      min-height: var(--agys-control-h);
      box-sizing: border-box;
      padding: var(--agys-space-1) var(--agys-space-2);
      background: transparent;
      color: var(--agys-ink);
      border: none;
      border-radius: var(--agys-radius-sm);
      font-family: var(--agys-font);
      font-size: 12px;
      text-align: left;
      cursor: pointer;
    }
    .scatter-legend-row:hover {
      background: var(--agys-hover);
    }
    .scatter-legend-row:active {
      background: var(--agys-pressed);
    }
    .scatter-legend-row[aria-pressed='true'],
    .scatter-legend-row[aria-pressed='true']:hover {
      background: var(--agys-seg-selected);
      box-shadow: var(--agys-lift-1);
      font-weight: 600;
    }
    .scatter-legend-row[data-dimmed]:not(:hover):not(:focus-visible) {
      color: var(--agys-ink-soft);
    }
    .scatter-legend-row[data-dimmed] .scatter-legend-dot {
      opacity: 0.45;
    }
    .scatter-legend-swatch-group {
      display: flex;
      align-items: center;
      gap: var(--agys-space-2);
      min-width: 0;
    }
    .scatter-legend-dot {
      width: var(--agys-space-3);
      height: var(--agys-space-3);
      border-radius: var(--alphaearth-pill-radius);
      flex-shrink: 0;
    }
    .scatter-legend-label {
      min-width: 0;
      overflow-wrap: break-word;
    }
    .scatter-legend-count {
      margin-inline-start: auto;
      padding: 2px 6px;
      background: var(--agys-sunken);
      color: var(--agys-ink-soft);
      border-radius: var(--alphaearth-pill-radius);
      font-family: var(--agys-font-mono);
      font-size: 11px;
      font-weight: 400;
      line-height: 1.2;
      font-variant-numeric: tabular-nums;
      flex-shrink: 0;
    }
    .scatter-legend-row:hover .scatter-legend-count,
    .scatter-legend-row[aria-pressed='true'] .scatter-legend-count {
      background: color-mix(in srgb, var(--agys-ink) 12%, var(--agys-sunken));
      color: var(--agys-ink);
    }
    .scatter-legend-more {
      padding: 0 var(--agys-space-2);
      color: var(--agys-ink-soft);
      font-size: 10px;
    }
    .scatter-colorbar {
      display: flex;
      flex-direction: column;
      gap: var(--agys-space-1);
      min-width: min(140px, 100%);
    }
    .scatter-viridis-bar {
      height: var(--agys-space-3);
      box-sizing: border-box;
      border-radius: var(--agys-radius-sm);
      border: 1px solid var(--agys-rule);
      background: linear-gradient(
        90deg,
        var(--alphaearth-viridis-0) 0%,
        var(--alphaearth-viridis-1) 25%,
        var(--alphaearth-viridis-2) 50%,
        var(--alphaearth-viridis-3) 75%,
        var(--alphaearth-viridis-4) 100%
      );
    }
    .scatter-colorbar-range {
      display: flex;
      justify-content: space-between;
      gap: var(--agys-space-2);
      color: var(--agys-ink-soft);
      font-family: var(--agys-font-mono);
      font-variant-numeric: tabular-nums;
      font-size: 11px;
    }
    .scatter-tooltip {
      position: absolute;
      pointer-events: none;
      display: flex;
      flex-direction: column;
      gap: 2px;
      box-sizing: border-box;
      max-width: min(240px, calc(100% - 2 * var(--agys-space-2)));
      padding: var(--agys-space-2) var(--agys-space-3);
      background: var(--agys-card);
      color: var(--agys-ink);
      border: 1px solid var(--agys-card-edge);
      border-radius: var(--agys-radius-md);
      box-shadow: var(--agys-lift-2);
      font-family: var(--agys-font);
      font-size: 11px;
      z-index: 10;
    }
    .scatter-tooltip-title {
      font-weight: 600;
      color: var(--agys-ink);
    }
    .scatter-tooltip-coords {
      color: var(--agys-ink-soft);
      font-family: var(--agys-font-mono);
      font-variant-numeric: tabular-nums;
    }
    .scatter-tooltip-traj {
      color: var(--agys-accent-ink);
      font-family: var(--agys-font-mono);
      overflow-wrap: break-word;
    }
    .scatter-tooltip-row {
      color: var(--agys-ink-soft);
      overflow-wrap: break-word;
    }
    .scatter-tooltip-key {
      color: var(--agys-ink);
      font-weight: 500;
    }
  `,document.head.appendChild(n)}var Pe="[AlphaEarthViewer]",Hl=5,Ef=250,xf="460",Cf=[400,1600],wf=5e3,Pf="./api/workspace-file",Tf="./api/artifact",If="AlphaEarth Viewer",Mf="Ask your agent to visualise Earth Engine data and embeddings.",Rf="Loading map tiles\u2026",_f="Zoom in to view 10m layer",kf="Zoom in to view layer",Af=320,Df=300,Of=200,jf=2,Nf=1,$f=3,Ff=4;function oo(n){let e=n.opacity<Q;return!n.hidden&&!e?null:{...n.hidden?{visible:!1}:{},...e?{opacity:n.opacity}:{},...n.source===void 0?{}:{source:n.source},...n.hidden&&n.memberVisibility!==null&&n.memberVisibility.size>0?{memberVisibility:Object.fromEntries(n.memberVisibility)}:{}}}var Fe=class{persistedValue;inFlight=new Map;latestSeq=0;confirmedSeq=0;settledSeq=0;constructor(e){this.persistedValue=e}get persisted(){return this.persistedValue}get hasPending(){return this.inFlight.size>0}begin(e){let t=++this.latestSeq;return this.inFlight.set(t,e),t}resolve(e){if(!this.inFlight.has(e))return;let t=this.inFlight.get(e);this.inFlight.delete(e),e>this.confirmedSeq&&(this.confirmedSeq=e,this.persistedValue=t)}reject(e){if(!this.inFlight.has(e))return{rollback:!1};if(this.inFlight.delete(e),e<this.confirmedSeq)return{rollback:!1};let t=0,r;for(let[i,o]of this.inFlight)i>t&&(t=i,r=o);return t>e?{rollback:!1}:t>this.confirmedSeq?{rollback:!0,persisted:r}:{rollback:!0,persisted:this.persistedValue}}preview(e,t){return this.inFlight.size>0?t:e}recordIncoming(e){this.confirmedSeq<=this.settledSeq&&(this.persistedValue=e)}reconcile(e,t){return this.inFlight.size>0?(this.confirmedSeq<=this.settledSeq&&(this.persistedValue=e),t):(this.persistedValue=e,this.settledSeq=this.latestSeq,this.confirmedSeq=this.latestSeq,e)}};function Vf(n,e){return{datasetKey:n,source:e.source,visible:new Fe(e.visible!==!1),activeMethod:new Fe(e.activeMethod),colorBy:new Fe({colorBy:e.colorBy,colorByExplicit:e.colorByExplicit,hasClusterIds:e.hasClusterIds}),selectedIndices:new Fe(e.selectedIndices)}}function Je(n){return{visible:n.visible!==!1,activeMethod:n.activeMethod,colorBy:{colorBy:n.colorBy,colorByExplicit:n.colorByExplicit,hasClusterIds:n.hasClusterIds},selectedIndices:n.selectedIndices}}function St(n,e){let{visible:t,colorBy:r,colorByExplicit:i,hasClusterIds:o,selectedIndices:s,...a}=n,l=n.visible!==!1===e.visible?n.visible:e.visible;return{...a,...l!==void 0?{visible:l}:{},activeMethod:e.activeMethod,...e.colorBy.colorBy!==void 0?{colorBy:e.colorBy.colorBy}:{},...e.colorBy.colorByExplicit!==void 0?{colorByExplicit:e.colorBy.colorByExplicit}:{},...e.colorBy.hasClusterIds!==void 0?{hasClusterIds:e.colorBy.hasClusterIds}:{},...e.selectedIndices!==void 0?{selectedIndices:e.selectedIndices}:{}}}function Kf(n,e,t){let r={};for(let i of Object.keys(n)){let o=j(n,i);o!==void 0&&ce(r,i,o)}return ce(r,e,t),r}function Bf(n,e){return n!==null&&se(n)===se(e)&&n.title===e.title&&n.activeMethod===e.activeMethod&&(n.colorBy??Y)===(e.colorBy??Y)&&n.colorByExplicit===e.colorByExplicit&&yt(n.selectedIndices,e.selectedIndices)}function Gl(n,e,t,r,i){return n===void 0||n.source!==r?t??e:n.specValue!==e?e:i?n.value:n.persistedValue!==void 0&&t===void 0?e:t!==void 0&&t!==n.persistedValue?t:n.value}function zf(n){return JSON.stringify({tileUrl:n.tileUrl,attribution:an(n.attribution??Or),minZoom:Hn(n),source:n.source,labelPrefix:n.labelPrefix})}function Ul(n){return n===void 0?null:new Map(Object.entries(n))}function Yl(n){return[...n.filter(e=>!oe(e)),...n.filter(e=>oe(e))]}function Hf(n){let[e,t,r,i]=n;return[[t,e],[i,r]]}function Gf(n){let e=n.center?[n.center[0],n.center[1]]:[kr[0],kr[1]],t=n.zoom??Io,r=n.bounds?[n.bounds[0],n.bounds[1],n.bounds[2],n.bounds[3]]:void 0,i=n.viewRevision??null;return{center:e,zoom:t,bounds:r,key:JSON.stringify({center:e,zoom:t,bounds:r,viewRevision:i})}}function Uf(n,e){return n.center!==void 0||n.zoom!==void 0||n.bounds!==void 0||n.showLabels!==void 0||n.aoi!==void 0||n.drawnAoi!==void 0||Array.isArray(e[rt])}function Xl(n,e){return Object.keys(n.projections).length>0||R(e[_t])}function Yf(n,e){let t=e.getConversationId(),r=new URL(e.baseUrl,window.location.href),i=n.includes("/")||n.includes("\\"),o=i?Pf:Tf,s=i?"filepath":"filename",a=new URL(o,r);a.searchParams.set("conversationId",t),a.searchParams.set(s,n);let l=r.searchParams.get("token");return l&&a.searchParams.set("token",l),a.href}function Xf(n,e){try{return JSON.parse(n)}catch(t){throw new Error(`Projection manifest "${e}" is not valid JSON: ${me(t)}`)}}function Sn(n,e){let{revision:t,order:r,visible:i,colorBy:o,defaultColorBy:s,colorByExplicit:a,selectedIndices:l,...c}=n,d=n.method===le?H:n.method,u=e.activeMethod===d||n.allCoordinates?.[e.activeMethod]!==void 0?e.activeMethod:n.activeMethod,p=e.colorByExplicit??a,h=e.selectedIndices?.filter(f=>Number.isInteger(f)&&f>=0&&f<n.nSamples);return{...c,order:e.order,...e.visible!==void 0?{visible:e.visible}:{},title:e.title,activeMethod:u,colorBy:e.colorBy??o??Y,...e.defaultColorBy!==void 0?{defaultColorBy:e.defaultColorBy}:{},...e.revision!==void 0?{revision:e.revision}:{},...p!==void 0?{colorByExplicit:p}:{},...h!==void 0?{selectedIndices:h}:{}}}function so(n,e){if(n.colorByExplicit===!0)return n;let t=hi(n,e,n);if(t===void 0||t===n.colorBy)return n;let r=e.some(o=>o.visible),i=n.defaultColorBy??(r?n.colorBy??Y:void 0);return{...n,colorBy:t,...i!==void 0?{defaultColorBy:i}:{}}}var wr=class{container=null;workspaceMounted=!1;layersSection=null;legendView=null;diagnosticsView=null;projectionSection=null;projectionSectionDatasetKey=null;mapHost=null;scatterHost=null;map=null;scatterPane=null;projectionDatasetCache=new Map;inFlightProjectionLoads=new Map;projectionSyncStates=new Map;localProjections={};persistedProjectionKeys=new Set;currentProjection=null;lastScene=null;lastHarmonizedTargetsKey="";lastBrushedSelection=null;brushedSelectionSeq=0;sampleMarkers=new Cr({getThemeHost:()=>this.container??document.body,getColorEncoding:()=>this.scatterPane?.getColorEncoding()??null,getFallbackFill:()=>this.scatterPane?.getNoiseColor()??null,consumeMapClick:e=>this.aoiDrawControl?.handleMapClick(e)??!1,onHoverChange:e=>{this.scatterPane?.setExternalHover(e)},onSelectionChange:e=>{this.handleMarkerSelectionChange(e)}});basemap=new bn(e=>{console.warn(`${Pe} ${e}`),this.container?.dispatchEvent(new ee("Basemap failed to load",e))});aoiLayer=null;lastAoiKey="";drawnAoiField=new Fe(null);localDrawnAoi=null;aoiDrawControl=null;pendingClearSelectionTimer=null;layersView=null;basemapControl=null;agentAoiVisible=!0;agentAoiKey="";groupSeries=new Map;seriesStepRefByName=new Map;epochControllers=new Map;lastScrubbedGroupKey=null;prefetchSeriesSteps=[];activeSeriesLayer=null;activeSeriesLayerName=null;retainedSeriesNeighborName=null;seriesNeighborPrefetchTimer;seriesNeighborPrefetchReady=!1;seriesMapListenersAttached=!1;mapInteractionActive=!1;handleMapInteractionStart=()=>{this.mapInteractionActive=!0,this.invalidateSeriesNeighborPrefetch(!0)};handleMapInteractionEnd=()=>{this.mapInteractionActive=!1,this.updateSeriesNeighborPrefetchSchedule()};handleMapZoomEnd=()=>{this.syncMapStatus()};labelsOverlay=new bn(e=>{console.warn(`${Pe} ${e}`),this.container?.dispatchEvent(new ee("Reference labels failed to load",e))},"labels");labelsState=null;persistedShowLabels=!1;lastSpecShowLabels=null;labelsPostSeq=0;statusControl=null;statusPill=null;statusEl=null;lastStatusMessage="";trackedTileLayers=new Map;currentLayers=[];persistedLayerStates=void 0;persistedGroupStates=void 0;tileLayers=new Map;renderedSpecKeys=new Map;layerStates=new Map;currentGroups=[];groupStates=new Map;groupKeyByLayerName=new Map;uncommittedOpacityLayers=new Set;uncommittedGroupOpacity=new Set;pendingLayerPosts=new Map;groupEntrySync=new Map;reportedErrorSources=new Set;resizeObserver=null;pendingBounds=null;ctx=null;lastViewportKey="";reconcileSeq=0;projectionLoadSeq=0;projectionToggleSeq=0;lastToggledProjection=null;async init(e){this.container=e,this.sampleMarkers.invalidateTheme(),e.classList.add("viewer-container"),e.style.position="relative",e.style.width="100%",e.style.height="100%",e.style.display="flex",e.style.overflow="hidden",zl(),this.renderIdleScreen()}async destroy(){this.reconcileSeq++,this.projectionLoadSeq++,this.teardownWorkspace(),this.container&&(this.container.textContent="",this.container=null),this.ctx=null}themeChanged(){this.scatterPane?.refreshTheme(),this.sampleMarkers.refreshTheme(this.currentProjection,this.ctx?.getConversationId()),this.syncLegendSection()}getStateKey(e){let t=fi(e);return JSON.stringify({center:t.center??null,zoom:t.zoom??null,bounds:t.bounds??null,viewRevision:t.viewRevision??null,layers:Array.isArray(e[rt])?t.layers:null,layerStates:t.layerStates??null,groupStates:t.groupStates??null,showLabels:t.showLabels??null,aoi:t.aoi??null,drawnAoi:t.drawnAoi??null,projections:Xl(t,e)?t.projections:null})}async reconcile(e,t){this.ctx=t;let r=++this.reconcileSeq,i=++this.projectionLoadSeq;if(!this.container)return{status:"failed",message:"Viewer container is not initialized"};let o=fi(e),s=Uf(o,e),a=Xl(o,e);if(!s&&!a)return this.renderIdleScreen(),{status:"rendered"};this.persistedProjectionKeys=this.collectDatasetKeys(o.projections,t);let l=this.previewActiveProjection(o.projections,t),c=l?this.currentDatasetKey(l,t):null,d=we(this.localProjections);c!==(d?this.currentDatasetKey(d,t):null)&&this.projectionToggleSeq++;let u=this.projectionToggleSeq,p=()=>{if(this.projectionToggleSeq===u||this.lastToggledProjection===null)return!1;let C=j(o.projections,this.lastToggledProjection.source);return C===void 0?!1:this.lastToggledProjection.visible||C.visible!==!1&&this.currentDatasetKey(C,t)===this.lastToggledProjection.datasetKey},h=l!==null?await this.tryLoadProjectionDataset(l,t):{ok:!0,dataset:null};if(r!==this.reconcileSeq)return{status:"rendered"};for(i!==this.projectionLoadSeq&&!p()&&(i=++this.projectionLoadSeq);i===this.projectionLoadSeq;){let C=this.previewActiveProjection(o.projections,t),L=C?this.currentDatasetKey(C,t):null;if(L===c)break;if(c=L,h=C!==null?await this.tryLoadProjectionDataset(C,t):{ok:!0,dataset:null},r!==this.reconcileSeq)return{status:"rendered"};i!==this.projectionLoadSeq&&!p()&&(i=++this.projectionLoadSeq)}let f=p();if(!f&&!h.ok&&!s&&this.currentProjection===null&&this.map===null&&Object.keys(this.localProjections).length===0)return this.reportProjectionLoadError(h.error);let g=this.localProjections,m=this.currentProjection,b=!1,w=null,P=f||h.ok?null:{error:h.error};if(f||h.ok){let C=f?we(this.localProjections):null;if(g=this.commitReconciledProjections(o.projections,t,f),this.localProjections=g,this.pruneProjectionCaches(g,t),f){this.persistUnpatchedVisibilityChanges(t),g=this.localProjections;let L=we(g),_=L?this.currentDatasetKey(L,t):null,S=C?this.currentDatasetKey(C,t):null;_!==S&&_===c?(i=++this.projectionLoadSeq,h.ok?m=L!==null&&h.dataset!==null?Sn(h.dataset,L):null:L!==null&&(b=!0,w=me(h.error),this.handleActivationLoadFailure(L,h.error,i,this.projectionToggleSeq),g=this.localProjections)):(b=!0,_!==S&&this.activateLocalProjection(g,this.projectionToggleSeq))}else if(h.ok){let L=we(g);m=L!==null&&h.dataset!==null?Sn(h.dataset,L):null}}let M={...o,projections:g};try{if(this.lastScene=M,this.ensureWorkspaceShell(),this.reconcileLayerStates(M.layers,M.layerStates,M.groupStates),b){let L=we(this.localProjections);if(L!==null&&this.currentProjection!==null){let _=this.currentDatasetKey(L,t);if(this.currentDatasetKey(this.currentProjection,t)===_){let S=this.getCachedProjectionDataset(_)??this.currentProjection,v=Sn(S,L);this.syncProjectionSection(v),this.reconcileScatter(v)}}}else{if(this.syncProjectionSection(m),m!==null&&this.projectionSection&&(!this.projectionSection.hasUpdated||this.projectionSection.isUpdatePending)&&(await this.projectionSection.updateComplete,r!==this.reconcileSeq))return{status:"rendered"};i===this.projectionLoadSeq&&(m!==null?P===null&&this.reconcileScatter(m):(this.currentProjection!==null||P===null)&&(this.hideScatter(),this.syncSidebarPanels()))}if(await Rr("leaflet-js",()=>!!window.L),r!==this.reconcileSeq)return{status:"rendered"};let C=window.L;if(!C)throw new Error("Leaflet library failed to initialize");this.reconcileMap(C,this.lastScene??M)}catch(C){if(r!==this.reconcileSeq)return{status:"rendered"};this.syncMapStatus();let L=me(C);return console.error(`${Pe} reconcile error:`,C),this.container?.dispatchEvent(new ee("Map update failed",L)),{status:"failed",message:L}}return w!==null?{status:"failed",message:w}:P!==null?this.reportProjectionLoadError(P.error):{status:"rendered"}}previewActiveProjection(e,t){let r=null;for(let i of Object.keys(e)){let o=j(e,i);if(!o)continue;let s=o.visible!==!1,a=this.currentDatasetKey(o,t),l=this.projectionSyncStates.get(a),c=l?j(this.localProjections,i):void 0,d=c!==void 0&&this.currentDatasetKey(c,t)===a?c.visible!==!1:s;(l?l.visible.preview(s,d):s)&&(r===null||Ft(o,r)<0)&&(r=o)}return r}commitReconciledProjections(e,t,r=!1){r||this.projectionToggleSeq++;let i=r?we(this.localProjections)?.source??null:null,o={};for(let s of Object.keys(e)){let a=j(e,s);if(!a)continue;let l=this.currentDatasetKey(a,t),c=this.projectionSyncStates.get(l);if(!c){this.projectionSyncStates.set(l,Vf(l,a)),ce(o,s,r?St(a,{...Je(a),visible:s===i}):a);continue}let d=Je(a),u=j(this.localProjections,s),p=u!==void 0&&this.currentDatasetKey(u,t)===l,h=p?Je(u):d;r&&c.visible.recordIncoming(d.visible);let f=c.selectedIndices.hasPending,g={visible:r?s===i:c.visible.reconcile(d.visible,h.visible),activeMethod:c.activeMethod.reconcile(d.activeMethod,h.activeMethod),colorBy:c.colorBy.reconcile(d.colorBy,h.colorBy),selectedIndices:c.selectedIndices.reconcile(d.selectedIndices,h.selectedIndices)};!f&&this.lastBrushedSelection!==null&&this.lastBrushedSelection.datasetKey===l&&!yt(g.selectedIndices??[],this.lastBrushedSelection.indices)&&(this.brushedSelectionSeq++,this.lastBrushedSelection=null);let m=St(a,g),b=p&&m.defaultColorBy===void 0&&u.defaultColorBy!==void 0&&m.colorBy===u.colorBy;ce(o,s,b?{...m,defaultColorBy:u.defaultColorBy}:m)}return o}collectDatasetKeys(e,t){let r=new Set;for(let i of Object.keys(e)){let o=j(e,i);o!==void 0&&r.add(this.currentDatasetKey(o,t))}return r}syncLocalProjectionSpec(e){let t=j(this.localProjections,e.source);if(t===void 0||this.currentDatasetKey(t)!==this.currentDatasetKey(e))return;let r=St(t,{...Je(e),visible:t.visible!==!1});this.setLocalProjectionEntry(r.defaultColorBy===void 0&&e.defaultColorBy!==void 0?{...r,defaultColorBy:e.defaultColorBy}:r)}setLocalProjectionEntry(e){this.localProjections=Kf(this.localProjections,e.source,e),this.lastScene&&(this.lastScene={...this.lastScene,projections:this.localProjections})}getCachedProjectionDataset(e){let t=this.projectionDatasetCache.get(e);return t!==void 0&&(this.projectionDatasetCache.delete(e),this.projectionDatasetCache.set(e,t)),t}putCachedProjectionDataset(e,t){this.projectionDatasetCache.set(e,t);for(let r of this.projectionDatasetCache.keys()){if(this.projectionDatasetCache.size<=Ff)break;this.projectionDatasetCache.delete(r)}}pruneProjectionCaches(e,t){let r=this.collectDatasetKeys(e,t);for(let i of this.projectionDatasetCache.keys())r.has(i)||this.projectionDatasetCache.delete(i);for(let i of this.inFlightProjectionLoads.keys())r.has(i)||this.inFlightProjectionLoads.delete(i);for(let i of this.projectionSyncStates.keys())r.has(i)||this.projectionSyncStates.delete(i)}async tryLoadProjectionDataset(e,t){try{return{ok:!0,dataset:await this.loadProjectionDataset(e,t)}}catch(r){return{ok:!1,error:r}}}reportProjectionLoadError(e){let t=me(e);return console.error(`${Pe} projection load error:`,e),this.container?.dispatchEvent(new ee("Projection failed to load",t)),{status:"failed",message:t}}currentDatasetKey(e,t=this.ctx){return se(e,t?.getConversationId())}async loadProjectionDataset(e,t){let r=this.currentDatasetKey(e,t),i=this.getCachedProjectionDataset(r)??this.inFlightProjectionLoads.get(r);if(i!==void 0)return i;let o=this.fetchProjectionDataset(e.source,t);this.inFlightProjectionLoads.set(r,o);try{let s=await o;return this.inFlightProjectionLoads.get(r)===o&&this.putCachedProjectionDataset(r,s),s}finally{this.inFlightProjectionLoads.get(r)===o&&this.inFlightProjectionLoads.delete(r)}}async fetchProjectionDataset(e,t){let r=await Ve(Yf(e,t));if(!r.ok){let s=r.status===404?"file not found (HTTP 404)":`HTTP ${r.status}`;throw new Error(`Failed to load projection manifest "${e}": ${s}`)}let i=await r.text(),o=Xf(i,e);return da(o,e).dataset}ensureWorkspaceShell(){if(this.workspaceMounted&&this.mapHost&&this.scatterHost)return;if(!this.container)throw new Error("Viewer container is not initialized");let e=F("div","viewer-workspace"),t=F("div","viewer-host"),r=F("div","scatter-pane");e.appendChild(t),this.container.textContent="",this.container.appendChild(this.mountSidebar(e,r)),this.workspaceMounted=!0,this.mapHost=t,this.scatterHost=r}mountSidebar(e,t){let r=F("div","viewer-main");r.appendChild(e);let i=document.createElement("agys-sidebar");i.width=Af,i.role="complementary",i.ariaLabel="Map controls";let o=document.createElement("agys-sidebar-section");o.heading="Layers",o.fill=!0;let s=document.createElement("agys-sidebar-section");s.heading="Legend",s.fill=!0,s.weight=jf;let a=document.createElement("agys-sidebar-section");a.heading="Diagnostics",a.fill=!0,a.weight=Nf;let l=document.createElement("agys-sidebar-section");l.heading="Projection",l.fill=!0,l.weight=$f,l.minBodyHeight=Of,l.appendChild(t),i.append(o,s,a,l);let c=F("div","viewer-body");return c.append(r,i),this.layersSection=o,this.legendView=new xr(s,{onToggleCategorySelection:(d,u)=>{this.scatterPane?.toggleCategorySelection(d,u)}}),this.diagnosticsView=new mr(a,{onSelectRasterRole:(d,u)=>{this.handleSelectExclusiveLayer(d,u)}}),this.projectionSection=l,c}getLoadedProjectionKeys(){return this.ctx?this.collectDatasetKeys(this.localProjections,this.ctx):void 0}getUnoccludedLegendVisibility(e){let t=this.computeOccludedLayerNames();if(t.size===0)return e;let r=new Map(e);for(let i of t)r.set(i,!1);return r}syncLegendSection(e,t=this.getLoadedProjectionKeys()){let r=this.legendView;if(!r)return;let i=this.getUnoccludedLegendVisibility(e??this.getLayerVisibilityMaps().legendVisibility);r.update({layers:this.currentLayers,legendVisibility:i,projection:this.currentProjection,pointColorEncoding:this.scatterPane?.getColorEncoding()??null,loadedProjectionKeys:t,conversationId:this.ctx?.getConversationId()})}syncDiagnosticsSection(e,t=this.getLoadedProjectionKeys()){let r=this.diagnosticsView;if(!r)return;let i=e??this.getLayerVisibilityMaps().legendVisibility;r.update({layers:this.currentLayers,legendVisibility:i,projection:this.currentProjection,loadedProjectionKeys:t,viewDimension:this.scatterPane?.getViewDimension(),conversationId:this.ctx?.getConversationId()})}syncSidebarPanels(e){if(!this.legendView&&!this.diagnosticsView)return;let t=e??this.getLayerVisibilityMaps().legendVisibility,r=this.getLoadedProjectionKeys();this.syncLegendSection(t,r),this.syncDiagnosticsSection(t,r)}syncProjectionSection(e){let t=this.projectionSection;if(!t)return;t.hidden=e===null,t.badge=e?`n=${e.nSamples.toLocaleString("en-US")}`:"";let r=e?this.currentDatasetKey(e):null;r!==this.projectionSectionDatasetKey&&(this.projectionSectionDatasetKey=r,t.collapsed=!1)}clearHoveredSample(){this.sampleMarkers.setHoveredIndex(null),this.scatterPane?.setExternalHover(null)}reconcileMap(e,t){let r=t.showLabels,i=this.labelsState===null||this.labelsState.specVisible!==r?r??!1:this.labelsState.visible;this.ensureMap(e,t),this.reconcileLayers(e,t.layers),this.labelsState={visible:i,specVisible:r},this.reconcileLabels(e,i);let o=JSON.stringify(t.aoi??null);o!==this.agentAoiKey&&(this.agentAoiKey=o,this.agentAoiVisible=!0),this.reconcileAoi(e,t.aoi,this.aoiReferenceLon(t)),this.reconcileDrawnAoi(t.drawnAoi),this.sampleMarkers.reconcile(e,this.map,t,this.currentProjection,this.ctx?.getConversationId()),this.syncLayerControls(),this.syncSelectionDock()}reconcileScatter(e){let t=this.scatterHost;if(!t)return;let r=this.ctx?.getConversationId(),i=this.currentDatasetKey(e),o=this.currentProjection,s=o===null||this.currentDatasetKey(o)!==i;s&&(this.cancelPendingClearSelection(),this.clearHoveredSample(),this.lastBrushedSelection!==null&&this.lastBrushedSelection.datasetKey!==i&&(this.brushedSelectionSeq++,this.lastBrushedSelection=null));let a=this.getSupervisedTargets(),l=$t(a),c=this.lastHarmonizedTargetsKey!==l,d=so(e,a);if(this.syncLocalProjectionSpec(d),this.currentProjection=d,this.lastHarmonizedTargetsKey=l,!this.scatterPane){this.scatterPane=new gr(t,{onSelectionChange:u=>{this.handleScatterSelectionChange(u)},onHoverChange:u=>{this.handleScatterHoverChange(u)},onMethodChange:u=>{this.handleScatterMethodChange(u)},onViewDimensionChange:()=>{this.syncDiagnosticsSection()}}),this.scatterPane.update(d,r,a),this.syncSidebarPanels(),this.syncSelectionDock();return}(s||c||!Bf(o,d))&&this.scatterPane.update(d,r,a),!s&&c&&this.sampleMarkers.syncStyles(d,r),this.syncSidebarPanels(),this.syncSelectionDock()}async activateLocalProjection(e,t=null){this.syncLayersView();let r=we(e),i=this.ctx;if(r===null||!i){this.projectionLoadSeq++,this.syncProjectionSection(null),this.hideScatter(),this.syncSidebarPanels(),this.reconcileSceneAoi();return}let o=this.currentDatasetKey(r,i),s=++this.projectionLoadSeq,a=await this.tryLoadProjectionDataset(r,i);if(!a.ok){let c=this.handleActivationLoadFailure(r,a.error,s,t);c!==null&&i.notify(`AlphaEarthViewer: ${c}`);return}if(s!==this.projectionLoadSeq||a.dataset===null)return;let l=this.resolveFreshActiveDataset(o,a.dataset,i);l!==null&&(this.syncProjectionSection(l),!(this.projectionSection&&(!this.projectionSection.hasUpdated||this.projectionSection.isUpdatePending)&&(await this.projectionSection.updateComplete,s!==this.projectionLoadSeq||(l=this.resolveFreshActiveDataset(o,a.dataset,i),l===null)))&&this.finishActivatingProjection(l,i))}resolveFreshActiveDataset(e,t,r){let i=we(this.localProjections);return i===null||this.currentDatasetKey(i,r)!==e?null:Sn(t,i)}finishActivatingProjection(e,t){this.reconcileScatter(e),this.syncLayersView();let r=window.L;r&&this.map&&this.lastScene&&this.sampleMarkers.reconcile(r,this.map,this.lastScene,this.currentProjection,t.getConversationId()),this.reconcileSceneAoi()}reconcileSceneAoi(){let e=window.L;e&&this.map&&this.lastScene&&this.reconcileAoi(e,this.lastScene.aoi,this.aoiReferenceLon(this.lastScene))}handleActivationLoadFailure(e,t,r,i){let o=we(this.localProjections);if(i===null||i!==this.projectionToggleSeq||o===null||this.currentDatasetKey(o)!==this.currentDatasetKey(e))return r===this.projectionLoadSeq?this.reportProjectionLoadError(t).message:null;this.projectionToggleSeq++;let s=this.reportProjectionLoadError(t).message,a=this.currentProjection,l=a!==null?j(this.localProjections,a.source):void 0,c=a!==null&&l!==void 0&&this.currentDatasetKey(l)===this.currentDatasetKey(a),d=c&&a!==null?a.source:e.source,u=j(this.localProjections,d);u!==void 0&&(this.lastToggledProjection={source:d,datasetKey:this.currentDatasetKey(u),visible:c});let p=xi(this.localProjections,d,c);return p!==null&&(this.applyAndPersistVisibilityChanges(p),this.activateLocalProjection(this.localProjections)),s}setProjectionVisible(e,t){let r=j(this.localProjections,e),i=xi(this.localProjections,e,t);if(r===void 0||i===null)return;let o=++this.projectionToggleSeq;this.lastToggledProjection={source:e,datasetKey:this.currentDatasetKey(r),visible:t},this.applyAndPersistVisibilityChanges(i,!0),this.activateLocalProjection(this.localProjections,o)}applyAndPersistVisibilityChanges(e,t=!1){let r=new Set;for(let i of e){let o=j(this.localProjections,i.source);o!==void 0&&(r.add(i.source),this.setLocalProjectionEntry(St(o,{...Je(o),visible:i.visible})))}this.ctx&&this.submitVisibilityPatch(this.ctx,(i,o,s)=>r.has(i)||s.visible.hasPending||s.visible.persisted!==o,t)}persistUnpatchedVisibilityChanges(e){this.submitVisibilityPatch(e,(t,r,i)=>!i.visible.hasPending&&i.visible.persisted!==r)}submitVisibilityPatch(e,t,r=!1){let i={},o=[];for(let a of Object.keys(this.localProjections)){let l=j(this.localProjections,a);if(l===void 0)continue;let c=l.visible!==!1,d=this.buildProjectionEntryPatch(l,{[xe]:c},e);if(d===null)continue;let u=this.projectionSyncStates.get(d.datasetKey);if(u===void 0||!t(a,c,u))continue;let p=this.beginProjectionFieldMutation("visible",c,d.datasetKey);p!==null&&(ce(i,l.source,{[xe]:c}),o.push(p))}if(o.length===0)return;let s={[_t]:i};e.postState(s).then(()=>{for(let{sync:a,seq:l}of o)this.resolveProjectionFieldMutation(a,"visible",l)}).catch(a=>{let l=me(a);console.warn(`${Pe} Failed to post projection state:`,a);let c=!1;for(let{sync:d,seq:u}of o)this.rejectProjectionVisibilityMutation(d,u)&&(c=!0);if(c){let d=r?++this.projectionToggleSeq:null;if(d!==null){let u=we(this.localProjections);this.lastToggledProjection=u!==null?{source:u.source,datasetKey:this.currentDatasetKey(u),visible:!0}:null}this.activateLocalProjection(this.localProjections,d)}this.container?.dispatchEvent(new ee("Failed to save projection state",l))})}handleScatterSelectionChange(e){this.cancelPendingClearSelection();let t=this.currentProjection;if(!t)return;this.brushedSelectionSeq++,this.lastBrushedSelection=null;let r=[...e],i={...t,selectedIndices:r};this.currentProjection=i,this.syncLocalProjectionSpec(i),this.sampleMarkers.syncStyles(i,this.ctx?.getConversationId()),this.syncLegendSection(),this.syncSelectionDock(),this.persistProjectionField("selectedIndices",r,{[kt]:r})}handleMarkerSelectionChange(e){this.cancelPendingClearSelection();let t=this.currentProjection;if(!t)return;this.brushedSelectionSeq++,this.lastBrushedSelection=null;let r={...t,selectedIndices:e};this.currentProjection=r,this.syncLocalProjectionSpec(r),this.scatterPane?.update(r,this.ctx?.getConversationId(),this.getSupervisedTargets()),this.syncLegendSection(),this.syncSelectionDock(),this.persistProjectionField("selectedIndices",e,{[kt]:e})}handleScatterHoverChange(e){this.scatterPane?.setExternalHover(null),this.sampleMarkers.setHoveredIndex(e)}handleScatterMethodChange(e){let t=this.currentProjection;if(!t)return;let r={...t,activeMethod:e};this.currentProjection=r,this.syncLocalProjectionSpec(r),this.syncDiagnosticsSection(),this.persistProjectionField("activeMethod",e,{activeMethod:e})}handleProjectionColorByChange(e,t){let r=j(this.localProjections,e);if(r===void 0)return;let i=this.currentDatasetKey(r),o=r.visible!==!1&&this.currentProjection!==null&&this.currentDatasetKey(this.currentProjection)===i?this.currentProjection:null,s=t.length>0?t:Y,a=o===null?this.getProjectionColorByInfo(r).hasClusterIds:void 0,l=o!==null?ht(o):ht({colorBy:r.colorBy,hasClusterIds:a}),c=(o??r).colorByExplicit===!0,d=l===s;if(d&&c)return;let u=r.hasClusterIds===void 0&&a===!0,p=u?!0:r.hasClusterIds,h={colorBy:s,colorByExplicit:!0,...p!==void 0?{hasClusterIds:p}:{}};if(o!==null){let f={...o,colorBy:s,colorByExplicit:!0};this.currentProjection=f,this.syncLocalProjectionSpec(f);let g=this.ctx?.getConversationId();this.scatterPane?.update(f,g,this.getSupervisedTargets()),d||this.sampleMarkers.syncStyles(f,g),this.syncLayersView(),this.syncLegendSection()}else{let f=St(r,{...Je(r),colorBy:h});this.setLocalProjectionEntry(f),this.syncLayersView()}this.persistProjectionField("colorBy",h,{[Dn]:s,[On]:!0,...u?{[jn]:!0}:{}},r)}getProjectionColorByInfo(e){let t=this.projectionDatasetCache.get(this.currentDatasetKey(e)),r=t??e,i=t!==void 0?t.hasClusterIds===!0||t.clusterIds!==void 0:e.hasClusterIds??(e.colorBy===G||e.defaultColorBy===G);return{options:ga(r.metadataColumns??[],i),hasClusterIds:i}}resolveProjectionColorByView(e,t){let{options:r,hasClusterIds:i}=this.getProjectionColorByInfo(e);if(r.length===0)return;let o=this.projectionDatasetCache.get(this.currentDatasetKey(e)),s=hi(e,t,o);return{options:r,value:ya({colorBy:s,hasClusterIds:i},r)}}buildProjectionEntryPatch(e,t,r){let i=this.currentDatasetKey(e,r),o=j(this.localProjections,e.source);return o===void 0||this.currentDatasetKey(o,r)!==i||!this.persistedProjectionKeys.has(i)?null:{datasetKey:i,patch:{[_t]:Is(e.source,t)}}}beginProjectionFieldMutation(e,t,r){let i=this.projectionSyncStates.get(r);if(i===void 0)return null;let o=i[e];return{sync:i,seq:o.begin(t)}}resolveProjectionFieldMutation(e,t,r){this.projectionSyncStates.get(e.datasetKey)===e&&e[t].resolve(r)}revertLocalProjectionField(e,t,r){if(this.projectionSyncStates.get(e.datasetKey)!==e)return null;let o=e[t].reject(r);if(!o.rollback)return null;let s=j(this.localProjections,e.source),a=s!==void 0&&this.currentDatasetKey(s)===e.datasetKey?St(s,{...Je(s),[t]:o.persisted}):void 0;return a!==void 0&&this.setLocalProjectionEntry(a),{persisted:o.persisted,revertedSpec:a}}rejectProjectionVisibilityMutation(e,t){return this.revertLocalProjectionField(e,"visible",t)?.revertedSpec!==void 0}rejectProjectionFieldMutation(e,t,r){let i=this.revertLocalProjectionField(e,t,r);if(i===null)return;let{persisted:o,revertedSpec:s}=i,a=this.currentProjection;if(!a||this.currentDatasetKey(a)!==e.datasetKey){this.syncLayersView();return}let l=this.getCachedProjectionDataset(e.datasetKey)??a,c=s!==void 0?Sn(l,s):St(a,{...Je(a),[t]:o}),d=this.getSupervisedTargets(),u=so(c,d);this.currentProjection=u,this.syncLocalProjectionSpec(u),this.lastHarmonizedTargetsKey=$t(d);let p=this.ctx?.getConversationId();this.scatterPane?.update(u,p,d),this.sampleMarkers.syncStyles(u,p),this.syncLayersView(),this.syncSidebarPanels(),this.syncSelectionDock()}persistProjectionField(e,t,r,i=this.currentProjection){let o=this.ctx;if(!o||!i)return;let s=this.buildProjectionEntryPatch(i,r,o);if(s===null)return;let a=this.beginProjectionFieldMutation(e,t,s.datasetKey);if(a===null)return;let{sync:l,seq:c}=a;o.postState(s.patch).then(()=>{this.resolveProjectionFieldMutation(l,e,c)}).catch(d=>{let u=me(d);console.warn(`${Pe} Failed to post projection state:`,d),this.rejectProjectionFieldMutation(l,e,c),this.container?.dispatchEvent(new ee("Failed to save projection state",u))})}hideScatter(){this.cancelPendingClearSelection(),this.clearHoveredSample(),this.brushedSelectionSeq++,this.lastBrushedSelection=null,this.sampleMarkers.clear(),this.scatterPane?.destroy(),this.scatterPane=null,this.currentProjection=null,this.lastHarmonizedTargetsKey="",this.syncSelectionDock()}teardownScatter(){this.projectionLoadSeq++,this.projectionToggleSeq++,this.lastToggledProjection=null,this.hideScatter(),this.inFlightProjectionLoads.clear(),this.projectionDatasetCache.clear(),this.projectionSyncStates.clear(),this.localProjections={},this.persistedProjectionKeys=new Set}ensureMap(e,t){let r=Gf(t);if(!this.map){this.createMap(e,r);return}this.basemap.ensureMounted(e,this.map),r.key!==this.lastViewportKey&&this.applyViewport(r)}createMap(e,t){this.ensureWorkspaceShell();let r=this.mapHost;if(!r)throw new Error("Viewer host is not initialized");let[i,o]=t.center;this.map=e.map(r,{center:[o,i],zoom:t.zoom,minZoom:Ct,maxZoom:Qe,zoomControl:!0}),this.map.attributionControl?.setPrefix?.(!1);let s=r.querySelector(".leaflet-control-zoom");s&&(e.DomEvent.disableClickPropagation(s),e.DomEvent.disableScrollPropagation(s)),this.ensureLabelsPane(this.map),t.bounds?this.applyViewport(t):(this.lastViewportKey=t.key,this.pendingBounds=null),this.basemap.ensureMounted(e,this.map);let a=F("div","tile-stream-status"),l=document.createElement("agys-status");a.appendChild(l);let c=e.control({position:"bottomright"});c.onAdd=()=>a,c.addTo(this.map),this.statusControl=c,this.statusPill=a,this.statusEl=l,this.lastStatusMessage="",this.basemapControl=new Zn(e,this.map,{onLabelsChange:u=>{this.setLabelsVisible(e,u)}});let d={onProjectionVisibleChange:(u,p)=>{this.setProjectionVisible(u,p)},onProjectionColorByChange:(u,p)=>{this.handleProjectionColorByChange(u,p)},onVisibleChange:(u,p)=>{this.setLayerVisible(u,p)},onOpacityChange:(u,p)=>{this.setLayerOpacity(u,p)},onOpacityCommit:(u,p)=>{this.commitLayerOpacity(u,p)},onGroupVisibleChange:(u,p)=>{this.setGroupVisible(u,p)},onGroupOpacityChange:(u,p)=>{this.applyGroupOpacity(u,p,!1)},onGroupOpacityCommit:(u,p)=>{this.applyGroupOpacity(u,p,!0)},onSelectEpoch:(u,p)=>{this.handleSelectEpoch(u,p)},onAgentAoiVisibleChange:u=>{this.setAgentAoiVisible(e,u)}};this.layersSection&&(this.layersView=new Lr(this.layersSection,d)),this.aoiDrawControl=new qn(e,this.map,u=>{this.handleUserDrawnAoi(u)},()=>{this.handleClearSelection()},()=>{this.cancelPendingClearSelection()}),this.syncSelectionDock(),this.map.on("click",u=>{if((u.originalEvent?.detail??1)>1&&this.cancelPendingClearSelection(),this.aoiDrawControl?.handleMapClick(u.latlng,u.originalEvent)){this.cancelPendingClearSelection();return}this.handleMapClick(e,u.latlng,u.originalEvent)}),this.map.on("zoomend",this.handleMapZoomEnd),this.observeResize(r)}observeResize(e){typeof ResizeObserver>"u"||(this.resizeObserver=new ResizeObserver(()=>{if(!(e.clientWidth<=0||e.clientHeight<=0)&&(this.map?.invalidateSize(),this.pendingBounds)){let t=this.pendingBounds;this.pendingBounds=null,this.map?.fitBounds(t,{animate:!1}),this.syncMapStatus()}}),this.resizeObserver.observe(e))}applyViewport(e){if(!this.map)return;if(this.lastViewportKey=e.key,e.bounds){let i=Hf(e.bounds);this.map.fitBounds(i);let o=this.mapHost,s=o!==null&&(o.clientWidth===0||o.clientHeight===0);this.pendingBounds=s?i:null;return}this.pendingBounds=null;let[t,r]=e.center;this.map.setView([r,t],e.zoom)}cancelPendingClearSelection(){this.pendingClearSelectionTimer!==null&&(clearTimeout(this.pendingClearSelectionTimer),this.pendingClearSelectionTimer=null)}handleMapClick(e,t,r){if(this.localDrawnAoi!==null||(this.currentProjection?.selectedIndices?.length??0)>0){r!==void 0?(this.cancelPendingClearSelection(),this.pendingClearSelectionTimer=setTimeout(()=>{this.pendingClearSelectionTimer=null,this.handleClearSelection()},Ef)):this.handleClearSelection();return}let i=q(t.lat),o=Ce(t.lng);if(this.ctx?.postState({lastClickedCoord:{lat:i,lon:o}}).catch(a=>{console.warn(`${Pe} Failed to post clicked coordinate:`,a)}),!this.map)return;let s=F("div","coord-popup");s.appendChild(F("div","coord-label","Clicked Coordinate")),s.appendChild(F("div","coord-value",`${i.toFixed(Hl)}, ${o.toFixed(Hl)}`)),e.popup({className:"coord-inspect-popup",autoPan:!0}).setLatLng(t).setContent(s).openOn(this.map)}handleClearSelection(){this.cancelPendingClearSelection(),this.localDrawnAoi!==null&&this.aoiDrawControl?.clearDrawnAoi(),(this.currentProjection?.selectedIndices?.length??0)>0&&this.handleMarkerSelectionChange([]),this.syncSelectionDock()}syncSelectionDock(){if(!this.aoiDrawControl)return;let e=this.currentProjection,t=e?.selectedIndices?.length??0,r=e!==null&&t>0,i=this.localDrawnAoi!==null,o=r||i,s=[];if(r&&e?s.push(`${t.toLocaleString("en-US")} of ${e.nSamples.toLocaleString("en-US")} samples selected`):i&&s.push("Selected region"),i&&this.localDrawnAoi){let a=vi(this.localDrawnAoi);a>0&&s.push(`${Si(a)} km\xB2`)}this.aoiDrawControl.setSelectionState({hasSelection:o,summary:s.length>0?s.join(" \xB7 "):null})}getSupervisedTargets(){if(this.currentLayers.length===0)return[];let{legendVisibility:e}=this.getLayerVisibilityMaps();return di(this.currentLayers,e)}syncSupervisedHarmony(){let e=this.currentProjection;if(!e)return;let t=this.getSupervisedTargets(),r=$t(t);if(this.lastHarmonizedTargetsKey===r)return;this.lastHarmonizedTargetsKey=r;let i=so(e,t);i!==e&&(this.currentProjection=i,this.syncLocalProjectionSpec(i));let o=this.ctx?.getConversationId();this.scatterPane?.update(i,o,t),this.sampleMarkers.syncStyles(i,o)}reconcileLayerStates(e,t,r){this.currentLayers=e,this.persistedLayerStates=t,this.persistedGroupStates=r;for(let[o,s]of[...this.groupEntrySync.entries()]){let a=j(r,o);s.current=s.field.reconcile(a,s.current),s.field.hasPending||this.groupEntrySync.delete(o)}let i=new Set(e.map(o=>o.name));for(let[o,s]of this.layerStates)i.has(o)||(s.source!==void 0&&this.reportedErrorSources.delete(s.source),this.layerStates.delete(o),this.uncommittedOpacityLayers.delete(o));for(let o of e)this.upsertLayerState(o,t?.[o.name]);this.reconcileGroupStates(e,r),this.rebuildGroupSeries()}rebuildGroupSeries(){let e=new Map,t=new Map;for(let r of this.currentGroups){let i=Kt(r.members);if(!(i.length<2)){e.set(r.key,i);for(let o=0;o<i.length;o++)for(let s of i[o].rasterLayers)t.set(s.name,{groupKey:r.key,index:o});this.epochControllers.has(r.key)||this.epochControllers.set(r.key,new vr)}}for(let r of[...this.epochControllers.keys()])e.has(r)||this.epochControllers.delete(r);this.lastScrubbedGroupKey!==null&&!e.has(this.lastScrubbedGroupKey)&&(this.lastScrubbedGroupKey=null),this.groupSeries=e,this.seriesStepRefByName=t}reconcileGroupStates(e,t){this.currentGroups=Ot(e);let r=new Map,i=new Set;for(let o of this.currentGroups){i.add(o.key);for(let u of o.members)r.set(u.name,o.key);let s=t?.[o.key],a=s!==void 0&&(s.source===void 0||o.source===void 0||s.source===o.source)?s:void 0,l=a===void 0?void 0:JSON.stringify(a),c=this.groupStates.get(o.key),d=this.groupEntrySync.get(o.key)?.field.hasPending===!0;c===void 0||c.source!==o.source?this.groupStates.set(o.key,{source:o.source,hidden:a?.visible===!1,opacity:a?.opacity??Q,memberVisibility:Ul(a?.memberVisibility),persistedKey:l}):(!d&&l!==c.persistedKey&&(c.hidden=a?.visible===!1,this.uncommittedGroupOpacity.has(o.key)||(c.opacity=a?.opacity??Q),c.memberVisibility=Ul(a?.memberVisibility)),c.persistedKey=l)}for(let o of[...this.groupStates.keys()])i.has(o)||(this.groupStates.delete(o),this.uncommittedGroupOpacity.delete(o));this.groupKeyByLayerName=r;for(let o of this.currentGroups){let s=this.groupStates.get(o.key);s?.hidden===!0&&o.members.some(a=>{let l=this.layerStates.get(a.name);return l!==void 0&&hn(l)})&&(s.hidden=!1,s.memberVisibility=null)}}getOrCreateGroupEntrySync(e){let t=this.groupEntrySync.get(e);if(t===void 0){let r=j(this.persistedGroupStates,e);t={field:new Fe(r),current:r},this.groupEntrySync.set(e,t)}return t}getServerGroupState(e){let t=this.groupEntrySync.get(e);return t!==void 0?t.current:j(this.persistedGroupStates,e)}clearGroupHidden(e){let t=this.groupKeyByLayerName.get(e),r=t===void 0?void 0:this.groupStates.get(t);if(t===void 0||r===void 0)return{};let i=this.getServerGroupState(t),o=i?.visible!==void 0||i?.memberVisibility!==void 0,s=r.opacity<=0,a=(i?.opacity??Q)<=0;return!r.hidden&&!o&&!s&&!a?{}:(r.hidden=!1,r.memberVisibility=null,(s||a)&&(r.opacity=Q,this.uncommittedGroupOpacity.delete(t)),{[t]:oo(r)})}reconcileLayers(e,t){let r=this.map;if(!r)return;let i=new Set(t.map(o=>o.name));this.removeStaleLayers(r,i);for(let o of t)this.upsertLayer(e,r,o);this.syncMountedLayers(r),this.bringVisibleLayersToFront(r,t),this.syncSupervisedHarmony()}removeStaleLayers(e,t){for(let[r,i]of this.tileLayers)t.has(r)||(this.untrackTileLayerLoading(i),e.removeLayer(i),this.tileLayers.delete(r),this.renderedSpecKeys.delete(r))}unmountTileLayer(e,t){this.setTileLayerHidden(t,!0);let r=this.trackedTileLayers.get(t);r&&this.resetTrackedTileLayer(r),e.removeLayer(t)}computeOccludedLayerNames(){let e=new Set,t=new Set;for(let r=this.currentLayers.length-1;r>=0;r--){let i=this.currentLayers[r];if(!(oe(i)||i.source===void 0))if(t.has(i.source))e.add(i.name);else{let o=this.layerStates.get(i.name),s=this.groupKeyByLayerName.get(i.name);o?.visible===!0&&this.effectiveLayerOpacity(i.name,o.opacity)>=1&&!this.uncommittedOpacityLayers.has(i.name)&&(s===void 0||!this.uncommittedGroupOpacity.has(s))&&t.add(i.source)}}return e}isTileLayerStreaming(e){return(this.trackedTileLayers.get(e)?.inFlightTiles.size??0)>0}canPrefetchSeriesNeighbors(){return this.activeSeriesLayer!==null&&this.prefetchSeriesSteps.length>=2&&!this.mapInteractionActive&&!this.isTileLayerStreaming(this.activeSeriesLayer)}cancelSeriesNeighborPrefetchTimer(){clearTimeout(this.seriesNeighborPrefetchTimer),this.seriesNeighborPrefetchTimer=void 0}invalidateSeriesNeighborPrefetch(e=!1){this.cancelSeriesNeighborPrefetchTimer();let t=this.seriesNeighborPrefetchReady||e&&this.retainedSeriesNeighborName!==null;this.seriesNeighborPrefetchReady=!1,e&&(this.retainedSeriesNeighborName=null),t&&this.map&&this.syncMountedLayers(this.map)}resetSeriesPrefetchState(){this.cancelSeriesNeighborPrefetchTimer(),this.activeSeriesLayer=null,this.activeSeriesLayerName=null,this.retainedSeriesNeighborName=null,this.seriesNeighborPrefetchReady=!1}syncSeriesMapListeners(e,t){t!==this.seriesMapListenersAttached&&(this.seriesMapListenersAttached=t,t?(e.on("movestart",this.handleMapInteractionStart),e.on("moveend",this.handleMapInteractionEnd),e.on("zoomstart",this.handleMapInteractionStart),e.on("zoomend",this.handleMapInteractionEnd)):(e.off?.("movestart",this.handleMapInteractionStart),e.off?.("moveend",this.handleMapInteractionEnd),e.off?.("zoomstart",this.handleMapInteractionStart),e.off?.("zoomend",this.handleMapInteractionEnd),this.mapInteractionActive=!1))}updateSeriesNeighborPrefetchSchedule(){if(!this.canPrefetchSeriesNeighbors()){this.cancelSeriesNeighborPrefetchTimer();return}this.seriesNeighborPrefetchReady||this.seriesNeighborPrefetchTimer!==void 0||(this.seriesNeighborPrefetchTimer=setTimeout(()=>{this.seriesNeighborPrefetchTimer=void 0,this.map&&(this.seriesNeighborPrefetchReady=!0,this.retainedSeriesNeighborName=null,this.syncMountedLayers(this.map))},Df))}resolvePrefetchSeriesKey(e){let t;for(let r=this.currentLayers.length-1;r>=0;r--){let i=this.currentLayers[r],o=this.seriesStepRefByName.get(i.name);if(!(o===void 0||e.has(i.name)||!this.isLayerStateShown(i.name))){if(o.groupKey===this.lastScrubbedGroupKey)return o.groupKey;t??=o.groupKey}}return t}isLayerStateShown(e){let t=this.layerStates.get(e);return t!==void 0&&t.visible&&this.effectiveLayerOpacity(e,t.opacity)>0}resolvePreloadedSeriesNeighbors(e,t){let r,i=ne,o=null,s=null,a=this.resolvePrefetchSeriesKey(t),l=a===void 0?[]:this.groupSeries.get(a)??[];if(this.prefetchSeriesSteps=l,l.length>=2)for(let d=this.currentLayers.length-1;d>=0;d--){let u=this.currentLayers[d],p=this.seriesStepRefByName.get(u.name);if(p!==void 0&&p.groupKey===a&&this.isLayerStateShown(u.name)){r=p.index,i=gt(u.layerRole)??ne,t.has(u.name)||(o=this.tileLayers.get(u.name)??null,s=o?u.name:null);break}}let c=new Set;if(r!==void 0&&o!==null)for(let d of[r-1,r+1])d>=0&&d<l.length&&c.add(yn(l[d],i).name);if(o!==this.activeSeriesLayer){let d=this.activeSeriesLayer,u=this.activeSeriesLayerName;this.activeSeriesLayer=o,this.activeSeriesLayerName=s,this.seriesNeighborPrefetchReady=!1,this.cancelSeriesNeighborPrefetchTimer(),this.retainedSeriesNeighborName=u!==null&&d!==null&&e.hasLayer(d)&&!this.isTileLayerStreaming(d)&&!this.mapInteractionActive&&c.has(u)?u:null}else this.canPrefetchSeriesNeighbors()||(this.seriesNeighborPrefetchReady=!1,this.cancelSeriesNeighborPrefetchTimer());return this.retainedSeriesNeighborName!==null&&!c.has(this.retainedSeriesNeighborName)&&(this.retainedSeriesNeighborName=null),this.seriesNeighborPrefetchReady?c:this.retainedSeriesNeighborName!==null?new Set([this.retainedSeriesNeighborName]):new Set}syncMountedLayers(e){let t=this.computeOccludedLayerNames();this.syncSeriesMapListeners(e,this.groupSeries.size>0);let r=this.resolvePreloadedSeriesNeighbors(e,t),i=!1;try{for(let o of this.currentLayers){let s=this.tileLayers.get(o.name),a=this.layerStates.get(o.name);if(!s||!a)continue;let l=this.seriesStepRefByName.has(o.name),c=a.visible&&!t.has(o.name),d=l&&!c&&r.has(o.name),u=c||d,p=this.effectiveLayerOpacity(o.name,a.opacity);if(s.setOpacity(l?c?p:0:p),u){let h=this.trackedTileLayers.get(s)?.hidden??!0,f=e.hasLayer(s);this.setTileLayerHidden(s,!c),f||s.addTo(e),c&&(!f||h)&&(i=!0)}else e.hasLayer(s)?this.unmountTileLayer(e,s):this.setTileLayerHidden(s,!0)}this.updateSeriesNeighborPrefetchSchedule()}finally{this.syncMapStatus()}return i}upsertLayerState(e,t){let r=Math.max(0,Math.min(1,e.opacity??Q)),i=e.visible!==!1,o=t!==void 0&&t.source===e.source?t:void 0,s=o?.visible,a=o?.opacity,l=this.layerStates.get(e.name);(l===void 0||l.source!==e.source||l.specOpacity!==r)&&this.uncommittedOpacityLayers.delete(e.name);let c=l!==void 0&&l.source===e.source&&l.specVisible===i?l.unhiddenOnInput:!1,d=(this.pendingLayerPosts.get(e.name)??0)>0,u=Gl(l===void 0?void 0:{value:l.opacity,specValue:l.specOpacity,persistedValue:l.persistedOpacity,source:l.source},r,a,e.source,d||this.uncommittedOpacityLayers.has(e.name)),p=Gl(l===void 0?void 0:{value:l.visible,specValue:l.specVisible,persistedValue:l.persistedVisible,source:l.source},i,s,e.source,d||c);this.layerStates.set(e.name,{visible:p,opacity:u,specVisible:i,specOpacity:r,persistedVisible:s,persistedOpacity:a,unhiddenOnInput:c,source:e.source})}upsertLayer(e,t,r){let i=this.tileLayers.get(r.name),o=this.renderedSpecKeys.get(r.name),s=zf(r),{visible:a,opacity:l}=this.getEffectiveLayerState(r);if(i&&o===s)return;i&&(this.untrackTileLayerLoading(i),t.removeLayer(i),this.tileLayers.delete(r.name),this.renderedSpecKeys.delete(r.name)),r.source!==void 0&&this.reportedErrorSources.delete(r.source);let c=this.seriesStepRefByName.has(r.name),d=Hn(r),u=e.tileLayer(r.tileUrl,{attribution:an(r.attribution??Or),opacity:a||!c?this.effectiveLayerOpacity(r.name,l):0,...d===void 0?{}:{minZoom:d},maxZoom:Qe,updateWhenIdle:!0,updateWhenZooming:!1,keepBuffer:1}),p=!1,h=()=>{if(p||r.source!==void 0&&this.reportedErrorSources.has(r.source)||this.tileLayers.get(r.name)!==u)return;p=!0,r.source!==void 0&&this.reportedErrorSources.add(r.source);let f=r.labelPrefix===void 0?"":` and labelPrefix=${JSON.stringify(r.labelPrefix)}`,g=r.source===void 0?"regenerate the tile URL and call add_layer to refresh it.":`regenerate its manifest (${r.source}) and call load_manifest with append=true${f} to refresh it.`,m=`Failed to load tiles for layer "${r.name}". If this is an Earth Engine layer, its tile token may have expired \u2014 `+g;console.warn(`${Pe} ${m}`),this.container?.dispatchEvent(new ee("Tile layer failed to load",m)),this.ctx?.notify(`AlphaEarthViewer: ${m}`)};this.trackTileLayerLoading(u,r.name,h,!0),this.tileLayers.set(r.name,u),this.renderedSpecKeys.set(r.name,s)}restoreZeroOpacity(e,t,r){return!r||t.opacity>0?!1:(t.opacity=Q,this.uncommittedOpacityLayers.delete(e),!0)}setLayerVisible(e,t){let r=this.map,i=this.tileLayers.get(e),o=this.layerStates.get(e);if(!r||!i||!o)return;let s=o.visible;o.visible=t,o.unhiddenOnInput=!1;let a=this.restoreZeroOpacity(e,o,t),l=t?this.clearGroupHidden(e):{},c=Object.keys(l).length>0,d=this.syncMountedLayers(r);(t&&!s||a||c||d)&&this.bringVisibleLayersToFront(r,this.currentLayers),this.syncSupervisedHarmony(),this.syncLayerControls(),this.persistStatePatch({[e]:this.buildLayerStateEntry(e,{visible:t,...a?{opacity:o.opacity}:{}})},l)}setGroupVisible(e,t){let r=this.map,i=this.currentGroups.find(w=>w.key===e),o=this.groupStates.get(e);if(!r||!i||!o)return;let s=o.hidden,a=o.opacity<=0,l={},c=o.memberVisibility,d=!t||c===null?null:[...c.values()].some(Boolean)?c:null,u=t&&!s&&d===null&&a&&i.members.some(w=>{let P=this.layerStates.get(w.name);return P!==void 0&&hn(P)}),p=t?null:new Map;if(!u){let w=i.members.some(P=>P.visible!==!1);for(let P of i.members){let M=this.layerStates.get(P.name);if(!M)continue;p?.set(P.name,hn(M));let C=w?P.visible!==!1:!0,L=t?d?.get(P.name)??C:!1,_=this.restoreZeroOpacity(P.name,M,L);(M.visible!==L||_)&&(M.visible=L,M.unhiddenOnInput=!1,l[P.name]=this.buildLayerStateEntry(P.name,{visible:L,..._?{opacity:M.opacity}:{}}))}}o.hidden=!t,o.memberVisibility=p,t&&a&&(o.opacity=Q,this.uncommittedGroupOpacity.delete(e));let h=this.getServerGroupState(e),f=h?.visible!==void 0||h?.memberVisibility!==void 0,m=!t||s||a||f?{[e]:oo(o)}:{},b=this.syncMountedLayers(r);(t||b)&&this.bringVisibleLayersToFront(r,this.currentLayers),this.syncSupervisedHarmony(),this.syncLayerControls(),this.persistStatePatch(l,m)}applyGroupOpacity(e,t,r){let i=this.map,o=this.groupStates.get(e);if(!i||!o)return;let s=Math.max(0,Math.min(1,t)),a=o.opacity;o.opacity=s,r?this.uncommittedGroupOpacity.delete(e):this.uncommittedGroupOpacity.add(e);let l=a>0!=s>0,c=this.syncMountedLayers(i);if(c&&this.bringVisibleLayersToFront(i,this.currentLayers),l&&this.syncSupervisedHarmony(),r||l||c?this.syncLayerControls():this.syncLayersView(),r){let d=oo(o);(d!==null||this.getServerGroupState(e)!==void 0)&&this.persistStatePatch({},{[e]:d})}}setLayerOpacity(e,t){this.applyLayerOpacity(e,t,!1)}commitLayerOpacity(e,t){this.applyLayerOpacity(e,t,!0)}applyLayerOpacity(e,t,r){let i=this.map,o=this.tileLayers.get(e),s=this.layerStates.get(e);if(!i||!o||!s)return;let a=s.opacity;s.opacity=t,r?this.uncommittedOpacityLayers.delete(e):this.uncommittedOpacityLayers.add(e);let l=!1;!s.visible&&t>0&&(s.visible=!0,s.unhiddenOnInput=!0,l=!0);let c=l||s.unhiddenOnInput,d=this.groupKeyByLayerName.get(e),u=!1;if(t>0&&d!==void 0){let b=this.groupStates.get(d);b!==void 0&&b.opacity<=0&&(b.opacity=Q,r||this.uncommittedGroupOpacity.add(d),u=!0)}let p=!1;r&&(s.unhiddenOnInput=!1,d!==void 0&&(p=this.uncommittedGroupOpacity.delete(d)));let h=r&&(c||t>0||p)?this.clearGroupHidden(e):{},f=u||Object.keys(h).length>0,g=this.syncMountedLayers(i),m=a>0!=t>0;(l||f||g)&&this.bringVisibleLayersToFront(i,this.currentLayers),(l||f||m)&&this.syncSupervisedHarmony(),!r&&!l&&!f&&!m&&!g?this.syncLayersView():this.syncLayerControls(),r&&this.persistStatePatch({[e]:this.buildLayerStateEntry(e,{...c?{visible:!0}:{},opacity:s.opacity})},h)}handleSelectExclusiveLayer(e,t){let r=this.map;if(!r)return!1;let i=typeof e=="string"?[e]:e;if(i.length===0)return!1;let o=new Set(t);if(!i.every(p=>o.has(p)))return!1;let s=new Set(i),a=new Map;for(let p of o)a.set(p,s.has(p));let l={},c=!1;for(let[p,h]of a){let f=this.layerStates.get(p);if(!f)continue;let g=this.restoreZeroOpacity(p,f,h);(f.visible!==h||g)&&(c=!0,f.visible=h,f.unhiddenOnInput=!1,l[p]=this.buildLayerStateEntry(p,{visible:h,...g?{opacity:f.opacity}:{}}))}let d=this.clearGroupHidden(i[0]),u=Object.keys(d).length>0;return!c&&Object.keys(l).length===0&&!u?!1:((c||u)&&(this.syncMountedLayers(r),this.bringVisibleLayersToFront(r,this.currentLayers),this.syncSupervisedHarmony(),this.syncLayerControls()),this.persistStatePatch(l,d),c||u)}handleSelectEpoch(e,t){let r=this.epochControllers.get(e)?.select(t);if(r===void 0)return;let i=this.lastScrubbedGroupKey!==e;this.lastScrubbedGroupKey=e,!this.handleSelectExclusiveLayer(r.selectedNames,r.seriesNames)&&i&&this.map&&this.syncMountedLayers(this.map)}effectiveLayerOpacity(e,t){let r=this.groupKeyByLayerName.get(e),i=r===void 0?Q:this.groupStates.get(r)?.opacity??Q;return Math.max(0,Math.min(1,t*i))}getEffectiveLayerState(e){let t=this.layerStates.get(e.name);return{visible:t?t.visible:e.visible!==!1,opacity:t?t.opacity:e.opacity??Q}}syncLayersView(e=this.getLayerVisibilityMaps()){if(!this.layersView)return;let r=Object.keys(this.localProjections).length>0&&this.currentLayers.length>0?di(this.currentLayers,e.legendVisibility):[];this.layersView.update({projections:ma(this.localProjections,i=>this.resolveProjectionColorByView(i,r)),items:Yl(this.currentLayers).map(i=>{let{visible:o,opacity:s}=this.getEffectiveLayerState(i),a=this.groupKeyByLayerName.get(i.name);return{key:Ne(i),name:i.name,visible:o,opacity:s,...a===void 0?{}:{groupKey:a},...oe(i)?{sampleOverlay:!0}:{}}}),groups:this.currentGroups.map(i=>{let o=this.buildGroupEpochState(i,e),s=this.groupStates.get(i.key)?.opacity;return{key:i.key,title:i.title,...s===void 0?{}:{opacity:s},...o===void 0?{}:{epoch:o}}}),agentAoi:this.lastScene?.aoi?{visible:this.agentAoiVisible}:null})}getLayerVisibilityMaps(){let e=new Map,t=new Map;for(let r of this.currentLayers){let{visible:i,opacity:o}=this.getEffectiveLayerState(r);e.set(r.name,i),t.set(r.name,i&&this.effectiveLayerOpacity(r.name,o)>0)}return{effectiveVisibility:e,legendVisibility:t}}buildGroupEpochState(e,{effectiveVisibility:t,legendVisibility:r}){let i=this.groupSeries.get(e.key),o=this.epochControllers.get(e.key);if(i===void 0||o===void 0)return;let s=i.some(d=>d.rasterLayers.some(u=>r.get(u.name)===!0)||d.sampleLayers.some(u=>r.get(u.name)===!0)),a=this.groupStates.get(e.key),l=a?.hidden?a.memberVisibility:null,c=o.sync(e.members,s?r:l??t,i);if(!(c.stepItems.length<2))return{view:c}}syncLayerControls(){let e=this.getLayerVisibilityMaps();this.syncLayersView(e),this.syncSidebarPanels(e.legendVisibility)}buildLayerStateEntry(e,t){let r=this.layerStates.get(e)?.source,i=this.persistedLayerStates?.[e]?.source!==void 0;return{...t,...r!==void 0?{source:r}:i?{source:null}:{}}}persistStatePatch(e,t={}){let r=Object.keys(e),i=Object.keys(t);if(r.length===0&&i.length===0||!this.ctx)return;for(let l of r)this.pendingLayerPosts.set(l,(this.pendingLayerPosts.get(l)??0)+1);let o={},s=[];for(let l of i){let c=j(t,l)??null,d=c??void 0,u=this.getServerGroupState(l),p=this.getOrCreateGroupEntrySync(l),h=p.field.begin(d);p.current=d,s.push({sync:p,seq:h}),ce(o,l,c===null?null:ni({...c},u))}let a={...r.length>0?{[kn]:e}:{},...i.length>0?{[An]:o}:{}};this.ctx.postState(a).then(()=>{for(let{sync:l,seq:c}of s)l.field.resolve(c)}).catch(l=>{for(let{sync:c,seq:d}of s){let u=c.field.reject(d);u.rollback&&(c.current=u.persisted)}console.warn(`${Pe} Failed to post layer state:`,l)}).finally(()=>{for(let l of r){let c=(this.pendingLayerPosts.get(l)??1)-1;c>0?this.pendingLayerPosts.set(l,c):this.pendingLayerPosts.delete(l)}})}bringVisibleLayersToFront(e,t){for(let r of Yl(t)){if(this.layerStates.get(r.name)?.visible===!1)continue;let o=this.tileLayers.get(r.name);o&&e.hasLayer(o)&&o.bringToFront?.()}}removeTileLayers(){this.resetSeriesPrefetchState(),this.map?this.syncSeriesMapListeners(this.map,!1):(this.seriesMapListenersAttached=!1,this.mapInteractionActive=!1);for(let e of this.tileLayers.values())this.untrackTileLayerLoading(e),this.map?.removeLayer(e);this.tileLayers.clear(),this.renderedSpecKeys.clear(),this.layerStates.clear(),this.currentGroups=[],this.groupStates.clear(),this.groupKeyByLayerName=new Map,this.uncommittedOpacityLayers.clear(),this.uncommittedGroupOpacity.clear(),this.pendingLayerPosts.clear(),this.groupEntrySync.clear(),this.persistedLayerStates=void 0,this.persistedGroupStates=void 0,this.reportedErrorSources.clear(),this.currentLayers=[],this.groupSeries=new Map,this.seriesStepRefByName=new Map,this.epochControllers.clear(),this.lastScrubbedGroupKey=null,this.prefetchSeriesSteps=[],this.syncMapStatus()}trackTileLayerLoading(e,t,r,i=!1){let o={inFlightTiles:new Set,tileStartAtMs:new WeakMap,retryTimers:new Map,retryAttempts:new WeakMap,lastLoadAtMs:null,hidden:i,detach:()=>{e.off?.("tileloadstart",s),e.off?.("tileload",a),e.off?.("tileabort",l),e.off?.("tileunload",l),e.off?.("tileerror",c)}},s=d=>{let u=d?.tile;u&&(o.retryAttempts.delete(u),o.inFlightTiles.add(u),o.tileStartAtMs.set(u,performance.now()),o.hidden||this.syncMapStatus(),e===this.activeSeriesLayer&&this.invalidateSeriesNeighborPrefetch())},a=d=>{let u=d?.tile;u&&(this.settleInFlightTile(e,o,u),this.map?.hasLayer(e)&&(o.lastLoadAtMs=performance.now()))},l=d=>{this.settleInFlightTile(e,o,d?.tile)},c=d=>{let u=d?.tile;if(!this.isLayerMountedOnMap(t,e)){this.settleInFlightTile(e,o,u);return}if(this.scheduleTileRetry(t,e,o,u))return;let p=this.hasRecentTileLoad(e,o,u);this.settleInFlightTile(e,o,u),!p&&r()};this.trackedTileLayers.set(e,o),e.on("tileloadstart",s),e.on("tileload",a),e.on("tileabort",l),e.on("tileunload",l),e.on("tileerror",c)}setTileLayerHidden(e,t){let r=this.trackedTileLayers.get(e);!r||r.hidden===t||(r.hidden=t)}untrackTileLayerLoading(e){let t=this.trackedTileLayers.get(e);t&&(t.detach(),this.trackedTileLayers.delete(e),this.resetTrackedTileLayer(t))}resetTrackedTileLayer(e){for(let t of e.retryTimers.values())window.clearTimeout(t);e.retryTimers.clear(),e.inFlightTiles.clear(),e.lastLoadAtMs=null}isLayerMountedOnMap(e,t){return this.tileLayers.get(e)===t&&!!this.map?.hasLayer(t)}settleInFlightTile(e,t,r){if(!r)return;let i=t.retryTimers.get(r);i!==void 0&&(window.clearTimeout(i),t.retryTimers.delete(r)),t.tileStartAtMs.delete(r),t.retryAttempts.delete(r),t.inFlightTiles.delete(r)&&(!t.hidden&&t.inFlightTiles.size===0&&this.syncMapStatus(),e===this.activeSeriesLayer&&t.inFlightTiles.size===0&&this.updateSeriesNeighborPrefetchSchedule())}hasRecentTileLoad(e,t,r){if(!this.map?.hasLayer(e)||t.lastLoadAtMs===null)return!1;let i=(r!==void 0?t.tileStartAtMs.get(r):void 0)??performance.now();return t.lastLoadAtMs>=i-wf}scheduleTileRetry(e,t,r,i){if(!i)return!1;if(r.retryTimers.has(i))return!0;let o=i.src;if(!o||o===window.L?.Util?.emptyImageUrl)return!1;let s=r.retryAttempts.get(i)??0,a=Cf[s];if(a===void 0)return!1;r.retryAttempts.set(i,s+1);let l=a+Math.random()*a,c=window.setTimeout(()=>{if(r.retryTimers.delete(i),!this.isLayerMountedOnMap(e,t)||i.isConnected===!1||i.src!==o){this.settleInFlightTile(t,r,i);return}i.removeAttribute?.("src"),i.src=o},l);return r.retryTimers.set(i,c),!0}resolveMapStatusMessage(){for(let r of this.trackedTileLayers.values())if(!r.hidden&&r.inFlightTiles.size>0)return Rf;if(!this.map||this.pendingBounds!==null)return"";let e=this.map.getZoom(),t=!1;for(let r of this.currentLayers){let i=Hn(r);if(i===void 0||e>=i)continue;let o=this.tileLayers.get(r.name);if(!(!o||!this.map.hasLayer(o)||this.trackedTileLayers.get(o)?.hidden||!this.isLayerStateShown(r.name))){if(oi(r))return _f;t=!0}}return t?kf:""}syncMapStatus(){let e=this.resolveMapStatusMessage();e!==this.lastStatusMessage&&(this.lastStatusMessage=e,this.statusPill?.classList.toggle("active",e.length>0),this.statusEl&&(this.statusEl.message=e))}aoiReferenceLon(e){return this.currentProjection!==null&&pn(this.currentProjection)?io(e,this.currentProjection):ro(e)}setAgentAoiVisible(e,t){this.agentAoiVisible=t;let r=this.lastScene;r&&this.reconcileAoi(e,r.aoi,this.aoiReferenceLon(r)),this.syncLayersView()}reconcileAoi(e,t,r){let i=this.map;if(!i)return;let o=this.agentAoiVisible?t:void 0,s=JSON.stringify({aoi:o??null,refLon:r??null});s!==this.lastAoiKey&&(this.aoiLayer&&(i.removeLayer(this.aoiLayer),this.aoiLayer=null,this.lastAoiKey=""),o&&(this.aoiLayer=e.geoJSON(ve(o,r),{interactive:!1,style:{className:"aoi-overlay"}}).addTo(i)),this.lastAoiKey=s)}reconcileDrawnAoi(e){let t=e??null,r=this.drawnAoiField.reconcile(t,this.localDrawnAoi);this.drawnAoiField.hasPending||(this.localDrawnAoi=r,this.aoiDrawControl?.setDrawnAoi(r),this.syncSelectionDock())}handleUserDrawnAoi(e){this.cancelPendingClearSelection();let t=this.ctx,r={drawnAoi:e},i=this.currentProjection,o=this.lastBrushedSelection,s=++this.brushedSelectionSeq,a,l=null;if(i&&pn(i)){let u=this.currentDatasetKey(i,t),p=i.selectedIndices??[];if(e!==null){let h=[];for(let f=0;f<i.geoPositions.length;f++){let g=i.geoPositions[f];g!==null&&ol(g[0],g[1],e)&&h.push(f)}this.lastBrushedSelection={datasetKey:u,indices:h},yt(p,h)||(a=h)}else{let h=this.lastBrushedSelection!==null&&this.lastBrushedSelection.datasetKey===u&&yt(p,this.lastBrushedSelection.indices);this.lastBrushedSelection=null,h&&p.length>0&&(a=[])}if(a!==void 0){let h={...i,selectedIndices:a},f=t?.getConversationId();if(this.currentProjection=h,this.syncLocalProjectionSpec(h),this.scatterPane?.update(h,f,this.getSupervisedTargets()),this.sampleMarkers.syncStyles(h,f),this.syncLegendSection(),t){let g=this.buildProjectionEntryPatch(h,{[kt]:a},t);g!==null&&(l=this.beginProjectionFieldMutation("selectedIndices",a,g.datasetKey),l!==null&&Object.assign(r,g.patch))}}}if(this.localDrawnAoi=e,this.syncSelectionDock(),!t)return;let c=this.drawnAoiField,d=c.begin(e);t.postState(r).then(()=>{this.drawnAoiField===c&&c.resolve(d),l!==null&&this.resolveProjectionFieldMutation(l.sync,"selectedIndices",l.seq)}).catch(u=>{let p=me(u);if(console.warn(`${Pe} Failed to post drawn AOI:`,u),this.drawnAoiField===c){let h=c.reject(d);h.rollback&&(this.localDrawnAoi=h.persisted,this.aoiDrawControl?.setDrawnAoi(h.persisted),this.syncSelectionDock(),this.brushedSelectionSeq===s&&(this.lastBrushedSelection=o))}l!==null&&this.rejectProjectionFieldMutation(l.sync,"selectedIndices",l.seq),this.container?.dispatchEvent(new ee("Failed to save drawn AOI",p))})}ensureLabelsPane(e){let t=e.getPane?.(br)??e.createPane?.(br);t&&(t.style.zIndex=xf,t.style.pointerEvents="none")}reconcileLabels(e,t){let r=this.labelsState?.specVisible;this.lastSpecShowLabels!==r&&(this.lastSpecShowLabels=r,this.persistedShowLabels=t,this.labelsPostSeq++),this.syncLabelsOverlay(e,t)}syncLabelsOverlay(e,t){if(this.basemapControl?.update({showLabels:t}),!t||!this.map){this.labelsOverlay.detach();return}this.labelsOverlay.ensureMounted(e,this.map)}setLabelsVisible(e,t){if(!this.map||t===(this.labelsState?.visible??!1))return;this.labelsState={visible:t,specVisible:this.labelsState?.specVisible},this.syncLabelsOverlay(e,t);let r=this.ctx;if(!r)return;let i=++this.labelsPostSeq;r.postState({showLabels:t}).then(()=>{i===this.labelsPostSeq&&(this.persistedShowLabels=t)}).catch(o=>{let s=me(o);console.warn(`${Pe} Failed to post showLabels state:`,o),i===this.labelsPostSeq&&this.labelsState&&(this.labelsState={visible:this.persistedShowLabels,specVisible:this.labelsState.specVisible},this.syncLabelsOverlay(e,this.persistedShowLabels)),this.container?.dispatchEvent(new ee("Failed to save reference labels",s))})}teardownMap(){this.drawnAoiField=new Fe(null),this.localDrawnAoi=null,this.brushedSelectionSeq++,this.lastBrushedSelection=null,this.labelsPostSeq++,this.persistedShowLabels=!1,this.lastSpecShowLabels=null,this.labelsOverlay.detach(),this.labelsState=null,this.sampleMarkers.destroy(),this.removeTileLayers(),this.aoiLayer&&(this.map?.removeLayer(this.aoiLayer),this.aoiLayer=null),this.lastAoiKey="",this.basemapControl?.destroy(),this.basemapControl=null,this.cancelPendingClearSelection(),this.aoiDrawControl?.destroy(),this.aoiDrawControl=null,this.layersView?.destroy(),this.layersView=null,this.agentAoiVisible=!0,this.agentAoiKey="",this.resizeObserver?.disconnect(),this.resizeObserver=null,this.pendingBounds=null,this.lastViewportKey="",this.statusControl?.remove(),this.statusControl=null,this.statusPill=null,this.statusEl=null,this.lastStatusMessage="",this.basemap.detach(),this.map&&(this.map.off?.("zoomend",this.handleMapZoomEnd),this.map.remove(),this.map=null)}teardownWorkspace(){this.teardownScatter(),this.teardownMap(),this.legendView?.destroy(),this.legendView=null,this.diagnosticsView?.destroy(),this.diagnosticsView=null,this.workspaceMounted=!1,this.layersSection=null,this.projectionSection=null,this.projectionSectionDatasetKey=null,this.mapHost=null,this.scatterHost=null,this.lastScene=null}renderIdleScreen(){if(this.teardownWorkspace(),!this.container||this.container.querySelector(".idle-host"))return;this.container.textContent="";let e=F("div","idle-host"),t=F("div","canvas-placeholder");t.appendChild(F("div","canvas-wordmark",If)),t.appendChild(F("div","idle-prompt",Mf)),e.appendChild(t),this.container.appendChild(e)}};Mr({factory:()=>new wr},{logPrefix:"AlphaEarthViewer"});
