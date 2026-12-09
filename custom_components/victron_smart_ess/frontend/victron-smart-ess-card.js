var Q=globalThis,ee=Q.ShadowRoot&&(Q.ShadyCSS===void 0||Q.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,se=Symbol(),we=new WeakMap,V=class{constructor(e,t,r){if(this._$cssResult$=!0,r!==se)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=e,this.t=t}get styleSheet(){let e=this.o,t=this.t;if(ee&&e===void 0){let r=t!==void 0&&t.length===1;r&&(e=we.get(t)),e===void 0&&((this.o=e=new CSSStyleSheet).replaceSync(this.cssText),r&&we.set(t,e))}return e}toString(){return this.cssText}},ke=n=>new V(typeof n=="string"?n:n+"",void 0,se),U=(n,...e)=>{let t=n.length===1?n[0]:e.reduce((r,i,s)=>r+(a=>{if(a._$cssResult$===!0)return a.cssText;if(typeof a=="number")return a;throw Error("Value passed to 'css' function must be a 'css' function result: "+a+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+n[s+1],n[0]);return new V(t,n,se)},Se=(n,e)=>{if(ee)n.adoptedStyleSheets=e.map(t=>t instanceof CSSStyleSheet?t:t.styleSheet);else for(let t of e){let r=document.createElement("style"),i=Q.litNonce;i!==void 0&&r.setAttribute("nonce",i),r.textContent=t.cssText,n.appendChild(r)}},ae=ee?n=>n:n=>n instanceof CSSStyleSheet?(e=>{let t="";for(let r of e.cssRules)t+=r.cssText;return ke(t)})(n):n;var{is:at,defineProperty:ot,getOwnPropertyDescriptor:lt,getOwnPropertyNames:ct,getOwnPropertySymbols:dt,getPrototypeOf:pt}=Object,te=globalThis,Ae=te.trustedTypes,ut=Ae?Ae.emptyScript:"",ht=te.reactiveElementPolyfillSupport,I=(n,e)=>n,oe={toAttribute(n,e){switch(e){case Boolean:n=n?ut:null;break;case Object:case Array:n=n==null?n:JSON.stringify(n)}return n},fromAttribute(n,e){let t=n;switch(e){case Boolean:t=n!==null;break;case Number:t=n===null?null:Number(n);break;case Object:case Array:try{t=JSON.parse(n)}catch{t=null}}return t}},Ee=(n,e)=>!at(n,e),Ce={attribute:!0,type:String,converter:oe,reflect:!1,useDefault:!1,hasChanged:Ee};Symbol.metadata??=Symbol("metadata"),te.litPropertyMetadata??=new WeakMap;var w=class extends HTMLElement{static addInitializer(e){this._$Ei(),(this.l??=[]).push(e)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(e,t=Ce){if(t.state&&(t.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(e)&&((t=Object.create(t)).wrapped=!0),this.elementProperties.set(e,t),!t.noAccessor){let r=Symbol(),i=this.getPropertyDescriptor(e,r,t);i!==void 0&&ot(this.prototype,e,i)}}static getPropertyDescriptor(e,t,r){let{get:i,set:s}=lt(this.prototype,e)??{get(){return this[t]},set(a){this[t]=a}};return{get:i,set(a){let o=i?.call(this);s?.call(this,a),this.requestUpdate(e,o,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(e){return this.elementProperties.get(e)??Ce}static _$Ei(){if(this.hasOwnProperty(I("elementProperties")))return;let e=pt(this);e.finalize(),e.l!==void 0&&(this.l=[...e.l]),this.elementProperties=new Map(e.elementProperties)}static finalize(){if(this.hasOwnProperty(I("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(I("properties"))){let t=this.properties,r=[...ct(t),...dt(t)];for(let i of r)this.createProperty(i,t[i])}let e=this[Symbol.metadata];if(e!==null){let t=litPropertyMetadata.get(e);if(t!==void 0)for(let[r,i]of t)this.elementProperties.set(r,i)}this._$Eh=new Map;for(let[t,r]of this.elementProperties){let i=this._$Eu(t,r);i!==void 0&&this._$Eh.set(i,t)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(e){let t=[];if(Array.isArray(e)){let r=new Set(e.flat(1/0).reverse());for(let i of r)t.unshift(ae(i))}else e!==void 0&&t.push(ae(e));return t}static _$Eu(e,t){let r=t.attribute;return r===!1?void 0:typeof r=="string"?r:typeof e=="string"?e.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(e=>this.enableUpdating=e),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(e=>e(this))}addController(e){(this._$EO??=new Set).add(e),this.renderRoot!==void 0&&this.isConnected&&e.hostConnected?.()}removeController(e){this._$EO?.delete(e)}_$E_(){let e=new Map,t=this.constructor.elementProperties;for(let r of t.keys())this.hasOwnProperty(r)&&(e.set(r,this[r]),delete this[r]);e.size>0&&(this._$Ep=e)}createRenderRoot(){let e=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Se(e,this.constructor.elementStyles),e}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(e=>e.hostConnected?.())}enableUpdating(e){}disconnectedCallback(){this._$EO?.forEach(e=>e.hostDisconnected?.())}attributeChangedCallback(e,t,r){this._$AK(e,r)}_$ET(e,t){let r=this.constructor.elementProperties.get(e),i=this.constructor._$Eu(e,r);if(i!==void 0&&r.reflect===!0){let s=(r.converter?.toAttribute!==void 0?r.converter:oe).toAttribute(t,r.type);this._$Em=e,s==null?this.removeAttribute(i):this.setAttribute(i,s),this._$Em=null}}_$AK(e,t){let r=this.constructor,i=r._$Eh.get(e);if(i!==void 0&&this._$Em!==i){let s=r.getPropertyOptions(i),a=typeof s.converter=="function"?{fromAttribute:s.converter}:s.converter?.fromAttribute!==void 0?s.converter:oe;this._$Em=i;let o=a.fromAttribute(t,s.type);this[i]=o??this._$Ej?.get(i)??o,this._$Em=null}}requestUpdate(e,t,r,i=!1,s){if(e!==void 0){let a=this.constructor;if(i===!1&&(s=this[e]),r??=a.getPropertyOptions(e),!((r.hasChanged??Ee)(s,t)||r.useDefault&&r.reflect&&s===this._$Ej?.get(e)&&!this.hasAttribute(a._$Eu(e,r))))return;this.C(e,t,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(e,t,{useDefault:r,reflect:i,wrapped:s},a){r&&!(this._$Ej??=new Map).has(e)&&(this._$Ej.set(e,a??t??this[e]),s!==!0||a!==void 0)||(this._$AL.has(e)||(this.hasUpdated||r||(t=void 0),this._$AL.set(e,t)),i===!0&&this._$Em!==e&&(this._$Eq??=new Set).add(e))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(t){Promise.reject(t)}let e=this.scheduleUpdate();return e!=null&&await e,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,s]of this._$Ep)this[i]=s;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[i,s]of r){let{wrapped:a}=s,o=this[i];a!==!0||this._$AL.has(i)||o===void 0||this.C(i,void 0,s,o)}}let e=!1,t=this._$AL;try{e=this.shouldUpdate(t),e?(this.willUpdate(t),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(t)):this._$EM()}catch(r){throw e=!1,this._$EM(),r}e&&this._$AE(t)}willUpdate(e){}_$AE(e){this._$EO?.forEach(t=>t.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(e)),this.updated(e)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(e){return!0}update(e){this._$Eq&&=this._$Eq.forEach(t=>this._$ET(t,this[t])),this._$EM()}updated(e){}firstUpdated(e){}};w.elementStyles=[],w.shadowRootOptions={mode:"open"},w[I("elementProperties")]=new Map,w[I("finalized")]=new Map,ht?.({ReactiveElement:w}),(te.reactiveElementVersions??=[]).push("2.1.2");var me=globalThis,Te=n=>n,re=me.trustedTypes,Ne=re?re.createPolicy("lit-html",{createHTML:n=>n}):void 0,Oe="$lit$",C=`lit$${Math.random().toFixed(9).slice(2)}$`,De="?"+C,mt=`<${De}>`,P=document,F=()=>P.createComment(""),B=n=>n===null||typeof n!="object"&&typeof n!="function",ge=Array.isArray,gt=n=>ge(n)||typeof n?.[Symbol.iterator]=="function",le=`[ 	
\f\r]`,W=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,je=/-->/g,Le=/>/g,L=RegExp(`>|${le}(?:([^\\s"'>=/]+)(${le}*=${le}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Me=/'/g,Pe=/"/g,He=/^(?:script|style|textarea|title)$/i,be=n=>(e,...t)=>({_$litType$:n,strings:e,values:t}),d=be(1),y=be(2),Nt=be(3),R=Symbol.for("lit-noChange"),u=Symbol.for("lit-nothing"),Re=new WeakMap,M=P.createTreeWalker(P,129);function ze(n,e){if(!ge(n)||!n.hasOwnProperty("raw"))throw Error("invalid template strings array");return Ne!==void 0?Ne.createHTML(e):e}var bt=(n,e)=>{let t=n.length-1,r=[],i,s=e===2?"<svg>":e===3?"<math>":"",a=W;for(let o=0;o<t;o++){let c=n[o],l,g,b=-1,v=0;for(;v<c.length&&(a.lastIndex=v,g=a.exec(c),g!==null);)v=a.lastIndex,a===W?g[1]==="!--"?a=je:g[1]!==void 0?a=Le:g[2]!==void 0?(He.test(g[2])&&(i=RegExp("</"+g[2],"g")),a=L):g[3]!==void 0&&(a=L):a===L?g[0]===">"?(a=i??W,b=-1):g[1]===void 0?b=-2:(b=a.lastIndex-g[2].length,l=g[1],a=g[3]===void 0?L:g[3]==='"'?Pe:Me):a===Pe||a===Me?a=L:a===je||a===Le?a=W:(a=L,i=void 0);let p=a===L&&n[o+1].startsWith("/>")?" ":"";s+=a===W?c+mt:b>=0?(r.push(l),c.slice(0,b)+Oe+c.slice(b)+C+p):c+C+(b===-2?o:p)}return[ze(n,s+(n[t]||"<?>")+(e===2?"</svg>":e===3?"</math>":"")),r]},G=class n{constructor({strings:e,_$litType$:t},r){let i;this.parts=[];let s=0,a=0,o=e.length-1,c=this.parts,[l,g]=bt(e,t);if(this.el=n.createElement(l,r),M.currentNode=this.el.content,t===2||t===3){let b=this.el.content.firstChild;b.replaceWith(...b.childNodes)}for(;(i=M.nextNode())!==null&&c.length<o;){if(i.nodeType===1){if(i.hasAttributes())for(let b of i.getAttributeNames())if(b.endsWith(Oe)){let v=g[a++],p=i.getAttribute(b).split(C),h=/([.?@])?(.*)/.exec(v);c.push({type:1,index:s,name:h[2],strings:p,ctor:h[1]==="."?de:h[1]==="?"?pe:h[1]==="@"?ue:D}),i.removeAttribute(b)}else b.startsWith(C)&&(c.push({type:6,index:s}),i.removeAttribute(b));if(He.test(i.tagName)){let b=i.textContent.split(C),v=b.length-1;if(v>0){i.textContent=re?re.emptyScript:"";for(let p=0;p<v;p++)i.append(b[p],F()),M.nextNode(),c.push({type:2,index:++s});i.append(b[v],F())}}}else if(i.nodeType===8)if(i.data===De)c.push({type:2,index:s});else{let b=-1;for(;(b=i.data.indexOf(C,b+1))!==-1;)c.push({type:7,index:s}),b+=C.length-1}s++}}static createElement(e,t){let r=P.createElement("template");return r.innerHTML=e,r}};function O(n,e,t=n,r){if(e===R)return e;let i=r!==void 0?t._$Co?.[r]:t._$Cl,s=B(e)?void 0:e._$litDirective$;return i?.constructor!==s&&(i?._$AO?.(!1),s===void 0?i=void 0:(i=new s(n),i._$AT(n,t,r)),r!==void 0?(t._$Co??=[])[r]=i:t._$Cl=i),i!==void 0&&(e=O(n,i._$AS(n,e.values),i,r)),e}var ce=class{constructor(e,t){this._$AV=[],this._$AN=void 0,this._$AD=e,this._$AM=t}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(e){let{el:{content:t},parts:r}=this._$AD,i=(e?.creationScope??P).importNode(t,!0);M.currentNode=i;let s=M.nextNode(),a=0,o=0,c=r[0];for(;c!==void 0;){if(a===c.index){let l;c.type===2?l=new q(s,s.nextSibling,this,e):c.type===1?l=new c.ctor(s,c.name,c.strings,this,e):c.type===6&&(l=new he(s,this,e)),this._$AV.push(l),c=r[++o]}a!==c?.index&&(s=M.nextNode(),a++)}return M.currentNode=P,i}p(e){let t=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(e,r,t),t+=r.strings.length-2):r._$AI(e[t])),t++}},q=class n{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(e,t,r,i){this.type=2,this._$AH=u,this._$AN=void 0,this._$AA=e,this._$AB=t,this._$AM=r,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let e=this._$AA.parentNode,t=this._$AM;return t!==void 0&&e?.nodeType===11&&(e=t.parentNode),e}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(e,t=this){e=O(this,e,t),B(e)?e===u||e==null||e===""?(this._$AH!==u&&this._$AR(),this._$AH=u):e!==this._$AH&&e!==R&&this._(e):e._$litType$!==void 0?this.$(e):e.nodeType!==void 0?this.T(e):gt(e)?this.k(e):this._(e)}O(e){return this._$AA.parentNode.insertBefore(e,this._$AB)}T(e){this._$AH!==e&&(this._$AR(),this._$AH=this.O(e))}_(e){this._$AH!==u&&B(this._$AH)?this._$AA.nextSibling.data=e:this.T(P.createTextNode(e)),this._$AH=e}$(e){let{values:t,_$litType$:r}=e,i=typeof r=="number"?this._$AC(e):(r.el===void 0&&(r.el=G.createElement(ze(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===i)this._$AH.p(t);else{let s=new ce(i,this),a=s.u(this.options);s.p(t),this.T(a),this._$AH=s}}_$AC(e){let t=Re.get(e.strings);return t===void 0&&Re.set(e.strings,t=new G(e)),t}k(e){ge(this._$AH)||(this._$AH=[],this._$AR());let t=this._$AH,r,i=0;for(let s of e)i===t.length?t.push(r=new n(this.O(F()),this.O(F()),this,this.options)):r=t[i],r._$AI(s),i++;i<t.length&&(this._$AR(r&&r._$AB.nextSibling,i),t.length=i)}_$AR(e=this._$AA.nextSibling,t){for(this._$AP?.(!1,!0,t);e!==this._$AB;){let r=Te(e).nextSibling;Te(e).remove(),e=r}}setConnected(e){this._$AM===void 0&&(this._$Cv=e,this._$AP?.(e))}},D=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(e,t,r,i,s){this.type=1,this._$AH=u,this._$AN=void 0,this.element=e,this.name=t,this._$AM=i,this.options=s,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=u}_$AI(e,t=this,r,i){let s=this.strings,a=!1;if(s===void 0)e=O(this,e,t,0),a=!B(e)||e!==this._$AH&&e!==R,a&&(this._$AH=e);else{let o=e,c,l;for(e=s[0],c=0;c<s.length-1;c++)l=O(this,o[r+c],t,c),l===R&&(l=this._$AH[c]),a||=!B(l)||l!==this._$AH[c],l===u?e=u:e!==u&&(e+=(l??"")+s[c+1]),this._$AH[c]=l}a&&!i&&this.j(e)}j(e){e===u?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,e??"")}},de=class extends D{constructor(){super(...arguments),this.type=3}j(e){this.element[this.name]=e===u?void 0:e}},pe=class extends D{constructor(){super(...arguments),this.type=4}j(e){this.element.toggleAttribute(this.name,!!e&&e!==u)}},ue=class extends D{constructor(e,t,r,i,s){super(e,t,r,i,s),this.type=5}_$AI(e,t=this){if((e=O(this,e,t,0)??u)===R)return;let r=this._$AH,i=e===u&&r!==u||e.capture!==r.capture||e.once!==r.once||e.passive!==r.passive,s=e!==u&&(r===u||i);i&&this.element.removeEventListener(this.name,this,r),s&&this.element.addEventListener(this.name,this,e),this._$AH=e}handleEvent(e){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,e):this._$AH.handleEvent(e)}},he=class{constructor(e,t,r){this.element=e,this.type=6,this._$AN=void 0,this._$AM=t,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(e){O(this,e)}};var vt=me.litHtmlPolyfillSupport;vt?.(G,q),(me.litHtmlVersions??=[]).push("3.3.3");var Ve=(n,e,t)=>{let r=t?.renderBefore??e,i=r._$litPart$;if(i===void 0){let s=t?.renderBefore??null;r._$litPart$=i=new q(e.insertBefore(F(),s),s,void 0,t??{})}return i._$AI(n),i};var ve=globalThis,$=class extends w{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let e=super.createRenderRoot();return this.renderOptions.renderBefore??=e.firstChild,e}update(e){let t=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(e),this._$Do=Ve(t,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return R}};$._$litElement$=!0,$.finalized=!0,ve.litElementHydrateSupport?.({LitElement:$});var _t=ve.litElementPolyfillSupport;_t?.({LitElement:$});(ve.litElementVersions??=[]).push("4.2.2");function ft(){let n=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return n==="h11"||n==="h12"?"h12":"h23"}function Ue(n,e,t){let r=n?.language||e||"en",i={language:r,system:void 0,comma_decimal:"en-US",decimal_comma:"de",space_comma:"fr",none:r},s=n?.number_format??"language",a=n?.time_format??"language",o;a==="12"?o="h12":a==="24"?o="h23":a==="system"&&(o=ft());let c=n?.time_zone==="local"?Intl.DateTimeFormat().resolvedOptions().timeZone:t;return{lang:r,numberLocale:s in i?i[s]:r,grouping:s!=="none",hourCycle:o,timeZone:c||t}}function yt(n){return n&&typeof n=="object"?n:{lang:n||"en",numberLocale:n||"en",grouping:!0,hourCycle:void 0,timeZone:"UTC"}}function Z(n,e,t){let r=yt(e);return n.toLocaleString(r.numberLocale,{...t,useGrouping:r.grouping})}function x(n,e="en"){return n==null||Number.isNaN(n)?"\u2013":`\u20AC ${Z(n,e,{minimumFractionDigits:3,maximumFractionDigits:3})}`}function _(n,e="en"){return n==null||Number.isNaN(n)?"\u2013":Math.abs(n)>=1e3?`${Z(n/1e3,e,{maximumFractionDigits:2})} kW`:`${Z(Math.round(n),e,{})} W`}function Ie(n,e="en"){return n==null||Number.isNaN(n)?"\u2013":`\u20AC ${Z(n,e,{minimumFractionDigits:2,maximumFractionDigits:2})}`}function We(n,e,t){let r=[],i=n.limits?.max_grid_import_w,s=n.limits?.max_grid_export_w,a=n.readings?.bms_charge_limit_w,o=n.readings?.max_feed_in_w;return i&&r.push([t("limit.import"),_(i,e)]),s&&r.push([t("limit.export"),_(s,e)]),a&&r.push([t("limit.bms"),_(a,e)]),typeof o=="number"&&!Number.isNaN(o)&&r.push([t("limit.feed_in"),o<0?t("limit.unlimited"):_(o,e)]),r}function E(n,e=1,t="",r="en"){if(n==null||Number.isNaN(n))return"\u2013";let i=Z(n,r,{maximumFractionDigits:e,minimumFractionDigits:0});return t?`${i} ${t}`:i}function Fe(n){return{hour:"2-digit",minute:"2-digit",timeZone:n.timeZone,...n.hourCycle?{hourCycle:n.hourCycle}:{}}}function _e(n,e){return n?new Date(n).toLocaleTimeString(e.lang,Fe(e)):"\u2013"}function fe(n,e){return n?new Date(n).toLocaleString(e.lang,{weekday:"short",...Fe(e)}):"\u2013"}function Be(n,e){return new Date(n).toLocaleTimeString(e.lang,{hour:e.hourCycle==="h23"?"2-digit":"numeric",timeZone:e.timeZone,...e.hourCycle?{hourCycle:e.hourCycle}:{}})}function Ge(n,e){let t=new Intl.DateTimeFormat("en-CA",{timeZone:e,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(n)),r=i=>t.find(s=>s.type===i)?.value??"";return`${r("year")}-${r("month")}-${r("day")}`}function H(n){return new Date(n).toISOString().replace(".000Z","+00:00")}function qe(n,e=[]){let t=n.flatMap(a=>[a.buy,a.sell]).filter(a=>a!=null).concat(e);if(!t.length)return{min:0,max:.5};let r=Math.min(0,...t),i=Math.max(0,...t),s=(i-r)*.08||.05;return r=r<0?r-s:0,i=i+s,{min:r,max:i}}function Ze(n,e,t){return t-(n-e.min)/(e.max-e.min)*t}function Ke(n,e){let t=new Map;for(let[r,i]of Object.entries(n)){let s=$t(r,e),a=t.get(s)??{};for(let[o,c]of Object.entries(i))a[o]=(a[o]??0)+(c??0);t.set(s,a)}return[...t.entries()].sort(([r],[i])=>r.localeCompare(i)).map(([r,i])=>({key:r,values:i}))}function $t(n,e){if(e==="day")return n;if(e==="month")return n.slice(0,7);if(e==="year")return n.slice(0,4);let t=new Date(`${n}T12:00:00Z`),r=(t.getUTCDay()+6)%7;t.setUTCDate(t.getUTCDate()-r+3);let i=new Date(Date.UTC(t.getUTCFullYear(),0,4)),s=1+Math.round(((t.getTime()-i.getTime())/864e5-3+(i.getUTCDay()+6)%7)/7);return`${t.getUTCFullYear()}-W${String(s).padStart(2,"0")}`}function Xe(n){return n.action==="charge"?"charge":n.action==="sell"?"sell":n.rejected.some(e=>e==="manual_block"||e==="blocked_window")?"blocked":n.candidate&&n.rejected.length?"rejected":"idle"}var T=170,k=6,K=1,z=34,ye=5,$e={charge:"var(--vse-charge)",sell:"var(--vse-sell)",idle:"var(--vse-idle)",blocked:"var(--vse-blocked)",rejected:"var(--vse-rejected)"};function xt(n){let e=n.max-n.min,t=e>.8?.2:e>.4?.1:e>.2?.05:.02,r=[];for(let i=Math.ceil(n.min/t)*t;i<=n.max+1e-9;i+=t)r.push(Math.round(i*1e3)/1e3);return r}function Ye(n){let{slots:e}=n,t=z+e.length*(k+K)+4,r=qe(e,n.threshold!==null?[n.threshold]:[]),i=p=>Ze(p,r,T),s=i(0),a=n.now?Date.parse(n.now):Date.now(),o=p=>z+p*(k+K),c=e.map((p,h)=>p.sell===null?null:`${o(h)+k/2},${i(p.sell)}`).filter(Boolean).join(" "),l=null;e.forEach((p,h)=>{let f=Date.parse(p.start),j=Date.parse(p.end);a>=f&&a<j&&(l=o(h)+(a-f)/(j-f)*k)});let g=new Intl.DateTimeFormat("en-GB",{hour:"2-digit",minute:"2-digit",hourCycle:"h23",timeZone:n.loc.timeZone}),b=e.map((p,h)=>({i:h,hm:g.format(new Date(p.start)),label:Be(p.start,n.loc)})).filter(({hm:p})=>p.endsWith(":00")&&Number(p.slice(0,2))%3===0),v=null;if(n.socForecast&&n.socForecast.length>1&&e.length){let p=Date.parse(e[0].start),h=Date.parse(e[e.length-1].end),f=h-p,j=n.socForecast.map(([ne,J])=>{let A=Date.parse(ne);return A<p||A>h?null:`${z+(A-p)/f*(e.length*(k+K))},${T-J/100*T}`}).filter(Boolean).join(" ");v=y`<polyline points=${j} fill="none" stroke="var(--vse-soc)" stroke-width="1.5" stroke-dasharray="4 3" />`}return y`
    <svg viewBox="0 0 ${t} ${T+26}" preserveAspectRatio="none" class="chart" role="img">
      ${xt(r).map(p=>y`
          <line x1=${z} x2=${t} y1=${i(p)} y2=${i(p)} class="grid ${p===0?"zero":""}" />
          <text x=${z-4} y=${i(p)+3} class="tick" text-anchor="end">${p.toFixed(2)}</text>`)}
      ${e.map((p,h)=>{if(p.buy===null)return null;let f=Xe(p),j=Math.min(i(p.buy),s),ne=Math.max(Math.abs(i(p.buy)-s),1),J=H(p.start),A=n.executed[J];return y`
          <g class="slot ${p.past?"past":""} ${n.selected===J?"selected":""}" @click=${()=>n.onSelect(p)}>
            <rect x=${o(h)-K/2} y="0" width=${k+K} height=${T+ye+4} class="hit" />
            <rect x=${o(h)} y=${j} width=${k} height=${ne} fill=${$e[f]} rx="1" />
            ${p.override?y`<circle cx=${o(h)+k/2} cy=${j-4} r="2" class="override" />`:null}
            ${A&&A!=="idle"&&A!=="none"?y`<rect x=${o(h)} y=${T+3} width=${k} height=${ye} fill=${$e[A]??$e.idle} />`:null}
          </g>`})}
      <polyline points=${c} fill="none" stroke="var(--vse-sell-line)" stroke-width="1.5" />
      ${n.threshold!==null?y`<line x1=${z} x2=${t} y1=${i(n.threshold)} y2=${i(n.threshold)} class="threshold" />`:null}
      ${v}
      ${l!==null?y`<line x1=${l} x2=${l} y1="0" y2=${T+ye+4} class="now" />`:null}
      ${b.map(({i:p,label:h})=>y`<text x=${o(p)} y=${T+22} class="tick">${h}</text>`)}
    </svg>`}var Je={en:{"tab.overview":"Overview","tab.planning":"Planning","tab.settings":"Settings","tab.history":"History","tab.diagnostics":"Diagnostics",simulation:"Simulation \u2013 nothing is written to Victron",loading:"Loading\u2026",not_loaded:"Victron Smart ESS is not loaded.","action.charge":"Charging","action.sell":"Selling","action.idle":"Normal ESS","action.none":"Not controlling","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Manual","controller.dess":"Victron DESS","mode.auto":"Automatic","mode.normal_ess":"Normal ESS","mode.force_charge":"Force charge","mode.force_sell":"Force sell","mode.off":"Off","label.mode":"Mode","label.reason":"Reason","label.controller":"In control","label.soc":"State of charge","label.capacity":"Capacity","label.available":"Available","label.battery_power":"Battery power","label.grid_power":"Grid","label.pv_power":"Solar","label.ev_power":"EV charger","label.buy":"Buy price","label.sell":"Sell price","label.next_charge":"Next charge","label.next_sell":"Next sell","label.margin":"Expected margin today","label.setpoint":"Target setpoint","label.safety":"Safety","label.communication":"Communication","label.limits":"Active limits","label.individual":"Batteries","label.forecast":"SoC forecast (estimate, ignores load and PV)","label.avg_buy":"Avg buy","label.avg_sell":"Avg sell","label.min":"Cheapest","label.max":"Most expensive","label.charge_time":"Charge time","label.sell_time":"Sell time","label.threshold":"Absolute charge price","label.now":"Now","label.planned":"Planned","label.executed":"Executed","label.power":"Expected setpoint","label.why":"Why","label.blocked_by":"Not done because","label.override":"Manual override","label.today":"Today","label.tomorrow":"Tomorrow","label.both":"Today + tomorrow",tomorrow_unavailable:"Prices for tomorrow are not available yet.",no_prices:"No price data available.","legend.charge":"Charge","legend.sell":"Sell","legend.idle":"Normal ESS","legend.blocked":"Blocked","legend.rejected":"Rejected (financial)","legend.sell_price":"Sell price","control.market_trading":"Market trading","control.auto_charge":"Automatic charging","control.auto_sell":"Automatic selling","control.simulation":"Simulation",ok:"OK","status.ok":"OK","status.warning":"Warning","status.trading_blocked":"Trading blocked","status.blocked":"Control blocked","comm.ok":"OK","comm.problem":"Problem","section.now":"Now","section.prices":"Prices and plan","section.system":"System","section.control":"Control","label.of":"of","limit.import":"Max. grid import","limit.export":"Max. grid export","limit.bms":"BMS charge limit","limit.feed_in":"GX feed-in limit","limit.unlimited":"Unlimited","limit.none":"No limits reported","override.auto":"Auto","override.charge":"Charge","override.sell":"Sell","override.idle":"Normal","override.block":"Block",admin_only:"Only administrators can change settings.",saved:"Saved",reset:"Restore defaults",clear_overrides:"Clear manual overrides","group.strategy":"Trading strategy","group.battery":"Battery","group.power":"Power","group.prices":"Energy prices","group.advanced":"Advanced","group.notifications":"Notifications","history.measured":"Measured","history.calculated":"Calculated (meter \xD7 price of that quarter)","history.empty":"No history recorded yet. Configure the grid import/export meters and battery power sensor to collect data.","history.note":"Grid import/export are totals for the whole site and are not attributed to the battery. Trading profit and self-consumption savings are not yet calculated (in development).","period.day":"Day","period.week":"Week","period.month":"Month","period.year":"Year","field.grid_import_kwh":"Grid import (kWh)","field.grid_export_kwh":"Grid export (kWh)","field.import_cost_eur":"Import cost (\u20AC)","field.export_revenue_eur":"Export revenue (\u20AC)","field.battery_charged_kwh":"Battery charged (kWh)","field.battery_discharged_kwh":"Battery discharged (kWh)","field.charge_minutes":"Active charging (min)","field.sell_minutes":"Active selling (min)","field.cycles":"Equivalent full cycles","diag.entities":"Selected entities","diag.actuator":"Victron control","diag.issues":"Safety conditions","diag.decision":"Last decision","diag.prices":"Price data","diag.copy":"Copy diagnostics","diag.copied":"Copied to clipboard","diag.download_hint":"Full export: Settings \u2192 Devices & services \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Download diagnostics (sensitive data removed).","diag.version":"Version","diag.method":"Control method","diag.desired":"Desired setpoint","diag.written":"Last written","diag.readback":"Reported back","diag.failures":"Write failures","diag.mismatches":"Feedback mismatches","diag.last_error":"Last error","diag.dess":"DESS state","diag.none":"None","editor.entry":"Installation","editor.view":"View","editor.title":"Title","view.full":"All tabs"},nl:{"tab.overview":"Overzicht","tab.planning":"Planning","tab.settings":"Instellingen","tab.history":"Historie","tab.diagnostics":"Diagnostiek",simulation:"Simulatie \u2013 er wordt niets naar Victron geschreven",loading:"Laden\u2026",not_loaded:"Victron Smart ESS is niet geladen.","action.charge":"Laden","action.sell":"Verkopen","action.idle":"Normaal ESS","action.none":"Geen aansturing","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Handmatig","controller.dess":"Victron DESS","mode.auto":"Automatisch","mode.normal_ess":"Normaal ESS","mode.force_charge":"Geforceerd laden","mode.force_sell":"Geforceerd verkopen","mode.off":"Uit","label.mode":"Modus","label.reason":"Reden","label.controller":"Regie bij","label.soc":"Laadtoestand","label.capacity":"Capaciteit","label.available":"Beschikbaar","label.battery_power":"Accuvermogen","label.grid_power":"Net","label.pv_power":"Zon","label.ev_power":"Laadpaal","label.buy":"Inkoopprijs","label.sell":"Terugleverprijs","label.next_charge":"Volgende laadactie","label.next_sell":"Volgende verkoop","label.margin":"Verwachte marge vandaag","label.setpoint":"Gewenst setpoint","label.safety":"Veiligheid","label.communication":"Communicatie","label.limits":"Actieve begrenzingen","label.individual":"Accu's","label.forecast":"SoC-voorspelling (schatting, zonder verbruik en zon)","label.avg_buy":"Gem. inkoop","label.avg_sell":"Gem. verkoop","label.min":"Goedkoopst","label.max":"Duurst","label.charge_time":"Laadduur","label.sell_time":"Verkoopduur","label.threshold":"Absolute laadprijs","label.now":"Nu","label.planned":"Gepland","label.executed":"Uitgevoerd","label.power":"Verwacht setpoint","label.why":"Waarom","label.blocked_by":"Niet uitgevoerd omdat","label.override":"Handmatig aanpassen","label.today":"Vandaag","label.tomorrow":"Morgen","label.both":"Vandaag + morgen",tomorrow_unavailable:"Prijzen voor morgen zijn nog niet beschikbaar.",no_prices:"Geen prijsgegevens beschikbaar.","legend.charge":"Laden","legend.sell":"Verkopen","legend.idle":"Normaal ESS","legend.blocked":"Geblokkeerd","legend.rejected":"Afgewezen (financieel)","legend.sell_price":"Verkoopprijs","control.market_trading":"Markthandel","control.auto_charge":"Automatisch laden","control.auto_sell":"Automatisch verkopen","control.simulation":"Simulatie",ok:"OK","status.ok":"In orde","status.warning":"Waarschuwing","status.trading_blocked":"Handel geblokkeerd","status.blocked":"Aansturing geblokkeerd","comm.ok":"In orde","comm.problem":"Probleem","section.now":"Nu","section.prices":"Prijzen en planning","section.system":"Systeem","section.control":"Bediening","label.of":"van","limit.import":"Max. netafname","limit.export":"Max. teruglevering","limit.bms":"BMS-laadlimiet","limit.feed_in":"GX-terugleverlimiet","limit.unlimited":"Onbeperkt","limit.none":"Geen limieten gemeld","override.auto":"Auto","override.charge":"Laden","override.sell":"Verkopen","override.idle":"Normaal","override.block":"Blokkeren",admin_only:"Alleen beheerders kunnen instellingen wijzigen.",saved:"Opgeslagen",reset:"Standaardwaarden herstellen",clear_overrides:"Handmatige aanpassingen wissen","group.strategy":"Handelsstrategie","group.battery":"Accu","group.power":"Vermogen","group.prices":"Energieprijzen","group.advanced":"Geavanceerd","group.notifications":"Notificaties","history.measured":"Gemeten","history.calculated":"Berekend (meter \xD7 prijs van dat kwartier)","history.empty":"Nog geen historie vastgelegd. Configureer de netimport-/exportmeters en de accuvermogensensor om gegevens te verzamelen.","history.note":"Netimport/-export zijn totalen voor de hele aansluiting en worden niet aan de accu toegerekend. Handelswinst en besparing door eigen verbruik worden nog niet berekend (in ontwikkeling).","period.day":"Dag","period.week":"Week","period.month":"Maand","period.year":"Jaar","field.grid_import_kwh":"Netimport (kWh)","field.grid_export_kwh":"Netexport (kWh)","field.import_cost_eur":"Inkoopkosten (\u20AC)","field.export_revenue_eur":"Terugleveropbrengst (\u20AC)","field.battery_charged_kwh":"Accu geladen (kWh)","field.battery_discharged_kwh":"Accu ontladen (kWh)","field.charge_minutes":"Actief laden (min)","field.sell_minutes":"Actief verkopen (min)","field.cycles":"Equivalente volledige cycli","diag.entities":"Geselecteerde entiteiten","diag.actuator":"Victron-aansturing","diag.issues":"Veiligheidsvoorwaarden","diag.decision":"Laatste beslissing","diag.prices":"Prijsgegevens","diag.copy":"Diagnostiek kopi\xEBren","diag.copied":"Gekopieerd naar klembord","diag.download_hint":"Volledige export: Instellingen \u2192 Apparaten & diensten \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Diagnostiek downloaden (gevoelige gegevens verwijderd).","diag.version":"Versie","diag.method":"Aansturingsmethode","diag.desired":"Gewenst setpoint","diag.written":"Laatst geschreven","diag.readback":"Teruggemeld","diag.failures":"Schrijffouten","diag.mismatches":"Afwijkende terugmeldingen","diag.last_error":"Laatste fout","diag.dess":"DESS-status","diag.none":"Geen","editor.entry":"Installatie","editor.view":"Weergave","editor.title":"Titel","view.full":"Alle tabbladen"}},Qe={en:{cheapest_quarter:"one of the cheapest quarters",most_expensive_quarter:"one of the most expensive quarters",trade_margin_ok:"trading margin above minimum",self_use_value_ok:"cheaper than expected future buy price",absolute_cheap_price:"price at or below absolute charge price",manual_override:"manual override",manual_block:"manually blocked",blocked_window:"blocked time window",margin_too_low:"margin too low",no_future_value:"no future sell or self-use value",better_for_self_use:"worth more for own use later",strategy_no_sell:"strategy does not sell",auto_sell_disabled:"automatic selling off",auto_charge_disabled:"automatic charging off",mode_off:"integration switched off",mode_normal_ess:"normal ESS mode",force_charge:"forced charge",force_sell:"forced sell",force_expired:"forced action ended",market_trading_off:"market trading off",trading_blocked:"trading blocked by safety",safety_block:"control blocked by safety",dess_active:"Victron Dynamic ESS active",no_plan_for_now:"no price for the current quarter",no_action_planned:"no action planned",above_restart_soc:"SoC above restart threshold",max_soc_reached:"maximum SoC reached",min_sell_soc_reached:"minimum sell SoC reached",below_restart_sell_soc:"SoC below sell restart threshold",soc_unknown:"SoC unknown",soc_invalid:"SoC invalid",soc_stale:"SoC outdated",individual_soc_unavailable:"individual battery SoC unavailable",price_unavailable:"current price unavailable",dess_state_unknown:"DESS state unknown",limits_not_confirmed:"installation limits not confirmed",setpoint_entity_unavailable:"setpoint entity unavailable",write_failures:"setpoint writes failing",readback_mismatch:"setpoint feedback differs",battery_temp_unavailable:"battery temperature unavailable",battery_temp_out_of_range:"battery temperature out of range",grid_power_unavailable:"grid power unavailable",planned_charge:"planned charge",planned_sell:"planned sell",tomorrow_prices_unavailable:"tomorrow's prices not yet available",manual_strategy:"manual strategy: only manual quarters are executed"},nl:{cheapest_quarter:"een van de goedkoopste kwartieren",most_expensive_quarter:"een van de duurste kwartieren",trade_margin_ok:"handelsmarge boven minimum",self_use_value_ok:"goedkoper dan verwachte toekomstige inkoopprijs",absolute_cheap_price:"prijs op of onder absolute laadprijs",manual_override:"handmatig ingesteld",manual_block:"handmatig geblokkeerd",blocked_window:"geblokkeerd tijdvak",margin_too_low:"marge te laag",no_future_value:"geen toekomstige verkoop- of eigen-gebruikwaarde",better_for_self_use:"later meer waard voor eigen verbruik",strategy_no_sell:"strategie verkoopt niet",auto_sell_disabled:"automatisch verkopen uit",auto_charge_disabled:"automatisch laden uit",mode_off:"integratie uitgeschakeld",mode_normal_ess:"normale ESS-modus",force_charge:"geforceerd laden",force_sell:"geforceerd verkopen",force_expired:"geforceerde actie be\xEBindigd",market_trading_off:"markthandel uit",trading_blocked:"handel geblokkeerd door veiligheid",safety_block:"aansturing geblokkeerd door veiligheid",dess_active:"Victron Dynamic ESS actief",no_plan_for_now:"geen prijs voor het huidige kwartier",no_action_planned:"geen actie gepland",above_restart_soc:"SoC boven herstartgrens",max_soc_reached:"maximale SoC bereikt",min_sell_soc_reached:"minimale verkoop-SoC bereikt",below_restart_sell_soc:"SoC onder herstartgrens verkopen",soc_unknown:"SoC onbekend",soc_invalid:"SoC ongeldig",soc_stale:"SoC verouderd",individual_soc_unavailable:"individuele accu-SoC niet beschikbaar",price_unavailable:"actuele prijs niet beschikbaar",dess_state_unknown:"DESS-status onbekend",limits_not_confirmed:"installatielimieten niet bevestigd",setpoint_entity_unavailable:"setpoint-entiteit niet beschikbaar",write_failures:"schrijven setpoint mislukt",readback_mismatch:"terugmelding setpoint wijkt af",battery_temp_unavailable:"accutemperatuur niet beschikbaar",battery_temp_out_of_range:"accutemperatuur buiten bereik",grid_power_unavailable:"netvermogen niet beschikbaar",planned_charge:"geplande laadactie",planned_sell:"geplande verkoop",tomorrow_prices_unavailable:"prijzen voor morgen nog niet beschikbaar",manual_strategy:"handmatige strategie: alleen handmatige kwartieren worden uitgevoerd"}};function ie(n){return n&&n.toLowerCase().startsWith("nl")?"nl":"en"}function N(n,e){return Je[n][e]??Je.en[e]??e}function S(n,e){let[t]=e.split(":");return Qe[n][t]??Qe.en[t]??e}var wt=["full","overview","planning","settings","history","diagnostics"],X=class extends ${constructor(){super(...arguments);this._entries=[]}setConfig(t){this._config=t}connectedCallback(){super.connectedCallback(),this._load()}async _load(){if(this.hass)try{this._entries=await this.hass.callWS({type:"victron_smart_ess/entries"})}catch{this._entries=[]}}updated(t){t.has("hass")&&!this._entries.length&&this._load()}_set(t,r){if(!this._config)return;let i={...this._config,[t]:r||void 0};this._config=i,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:i},bubbles:!0,composed:!0}))}render(){let t=ie(this.hass?.locale?.language??this.hass?.language),r=this._config??{type:"custom:victron-smart-ess-card"};return d`
      <label>${N(t,"editor.entry")}
        <select @change=${i=>this._set("entry_id",i.target.value)}>
          <option value="" ?selected=${!r.entry_id}>—</option>
          ${this._entries.map(i=>d`<option value=${i.entry_id} ?selected=${r.entry_id===i.entry_id}>${i.title}</option>`)}
        </select>
      </label>
      <label>${N(t,"editor.view")}
        <select @change=${i=>this._set("view",i.target.value)}>
          ${wt.map(i=>d`<option value=${i} ?selected=${(r.view??"full")===i}>${i==="full"?N(t,"view.full"):N(t,`tab.${i}`)}</option>`)}
        </select>
      </label>
      <label>${N(t,"editor.title")}
        <input type="text" .value=${r.title??""} @change=${i=>this._set("title",i.target.value)} />
      </label>
    `}};X.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},X.styles=U`
    :host { display: flex; flex-direction: column; gap: 12px; }
    label { display: flex; flex-direction: column; gap: 4px; font-size: 0.9em; }
    select, input { font: inherit; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  `;customElements.get("victron-smart-ess-card-editor")||customElements.define("victron-smart-ess-card-editor",X);var m=(n,e,t,r,i,s={})=>({key:n,group:e,type:t,label:{en:r[0],nl:r[1]},help:{en:i[0],nl:i[1]},...s}),et={max_self_consumption:{en:"Maximum self-consumption",nl:"Maximaal eigen verbruik"},balanced:{en:"Balanced",nl:"Gebalanceerd"},max_trading:{en:"Maximum market trading",nl:"Maximale markthandel"},cheap_charge_only:{en:"Cheap charging only",nl:"Alleen goedkoop inkopen"},manual:{en:"Fully manual",nl:"Volledig handmatig"},calendar_day:{en:"Per calendar day",nl:"Per kalenderdag"},rolling:{en:"Rolling 24 hours",nl:"Voortschrijdend 24 uur"},provider:{en:"Provider price (all-in)",nl:"Prijs van provider (all-in)"},formula:{en:"Formula",nl:"Formule"},provider_return:{en:"Provider feed-in price",nl:"Terugleverprijs van provider"},same_as_buy:{en:"Same as buy price (netting)",nl:"Gelijk aan inkoopprijs (saldering)"},consumer_excl_tax:{en:"Consumer price excl. energy tax",nl:"Consumentenprijs excl. energiebelasting"},market:{en:"Bare market price",nl:"Kale marktprijs"}},tt=[m("strategy","strategy","select",["Strategy","Strategie"],["How charging and selling are balanced against own consumption.","Hoe laden en verkopen worden afgewogen tegen eigen verbruik."],{options:["max_self_consumption","balanced","max_trading","cheap_charge_only","manual"]}),m("horizon","strategy","select",["Planning horizon","Planningshorizon"],["Quarter budgets per calendar day, or over the next 24 hours.","Kwartierbudgetten per kalenderdag, of over de komende 24 uur."],{options:["calendar_day","rolling"]}),m("charge_quarters","strategy","number",["Charge quarters","Laadkwartieren"],["Number of cheapest quarters selected for charging (max. charge duration).","Aantal goedkoopste kwartieren voor laden (max. laadduur)."],{min:0,max:96,step:1}),m("sell_quarters","strategy","number",["Sell quarters","Verkoopkwartieren"],["Number of most expensive quarters selected for selling (max. sell duration).","Aantal duurste kwartieren voor verkopen (max. verkoopduur)."],{min:0,max:96,step:1}),m("absolute_charge_price","strategy","number",["Absolute cheap charge price","Absolute goedkope laadprijs"],["At or below this buy price charging is allowed in any quarter (SoC limits still apply).","Op of onder deze inkoopprijs mag in ieder kwartier geladen worden (SoC-grenzen blijven gelden)."],{unit:"\u20AC/kWh",min:-1,max:1,step:.001}),m("min_margin","strategy","number",["Minimum margin","Minimale marge"],["Sell \u2212 buy / efficiency \u2212 wear must be at least this.","Verkoop \u2212 inkoop / rendement \u2212 slijtage moet minstens dit zijn."],{unit:"\u20AC/kWh",min:0,max:1,step:.001}),m("round_trip_efficiency","strategy","percent",["Round-trip efficiency","Round-trip-rendement"],["Energy out / energy in of the battery system.","Energie uit / energie in van het accusysteem."],{unit:"%",min:50,max:100,step:1}),m("battery_wear_cost","strategy","number",["Battery wear cost","Accuslijtagekosten"],["Cost per kWh cycled, deducted from every margin.","Kosten per gecyclede kWh, afgetrokken van iedere marge."],{unit:"\u20AC/kWh",min:0,max:.5,step:.001}),m("auto_charge","strategy","boolean",["Automatic charging","Automatisch laden"],["Allow planned and cheap-price charging.","Sta geplande en goedkope laadacties toe."]),m("auto_sell","strategy","boolean",["Automatic selling","Automatisch verkopen"],["Allow planned selling. Cheap charging keeps working when off.","Sta gepland verkopen toe. Goedkoop laden blijft werken als dit uit staat."]),m("max_charge_soc","battery","number",["Maximum charge SoC","Maximale laad-SoC"],["Automatic and forced charging stop here.","Automatisch en geforceerd laden stoppen hier."],{unit:"%",min:0,max:100,step:1}),m("restart_charge_soc","battery","number",["Restart charging below","Herstart laden onder"],["A new charge action only starts below this SoC.","Een nieuwe laadactie start alleen onder deze SoC."],{unit:"%",min:0,max:100,step:1}),m("min_sell_soc","battery","number",["Minimum sell SoC","Minimale verkoop-SoC"],["Selling stops here (energy reserve for own use).","Verkopen stopt hier (energiereserve voor eigen gebruik)."],{unit:"%",min:0,max:100,step:1}),m("restart_sell_soc","battery","number",["Restart selling from","Herstart verkopen vanaf"],["A new sell action only starts at or above this SoC.","Een nieuwe verkoopactie start pas vanaf deze SoC."],{unit:"%",min:0,max:100,step:1}),m("battery_min_temp_c","battery","number",["Minimum battery temperature","Minimale accutemperatuur"],["Trading is blocked below (needs temperature sensor).","Handel wordt eronder geblokkeerd (vereist temperatuursensor)."],{unit:"\xB0C",min:-30,max:30,step:1}),m("battery_max_temp_c","battery","number",["Maximum battery temperature","Maximale accutemperatuur"],["Trading is blocked above.","Handel wordt erboven geblokkeerd."],{unit:"\xB0C",min:20,max:80,step:1}),m("normal_setpoint_w","power","number",["Normal grid setpoint","Normaal gridsetpoint"],["Setpoint for normal ESS operation (negative = slight export).","Setpoint voor normaal ESS-bedrijf (negatief = lichte teruglevering)."],{unit:"W",min:-1e4,max:1e4,step:10}),m("charge_power_w","power","number",["Charge setpoint","Laadsetpoint"],["Grid import target while charging. Not the battery power.","Netimportdoel tijdens laden. Niet het accuvermogen."],{unit:"W",min:0,max:5e4,step:100}),m("sell_power_w","power","number",["Sell power","Verkoopvermogen"],["Grid export target while selling.","Netexportdoel tijdens verkopen."],{unit:"W",min:0,max:5e4,step:100}),m("force_max_minutes","power","number",["Max. forced action duration","Max. duur geforceerde actie"],["Forced charge/sell stops automatically after this time.","Geforceerd laden/verkopen stopt automatisch na deze tijd."],{unit:"min",min:5,max:1440,step:5}),m("tariff.buy_model","prices","select",["Buy price model","Inkoopprijsmodel"],["All-in price from the provider, or a formula from the market price.","All-in prijs van de provider, of een formule op de marktprijs."],{options:["provider","formula"]}),m("tariff.sell_model","prices","select",["Sell price model","Terugleverprijsmodel"],["Used when netting is not active. Zonneplan: 'provider feed-in price' uses the integration's return_price.","Gebruikt als saldering niet actief is. Zonneplan: 'terugleverprijs van provider' gebruikt de return_price van de integratie."],{options:["provider_return","consumer_excl_tax","same_as_buy","formula","market"]}),m("tariff.netting_enabled","prices","boolean",["Netting (salderingsregeling)","Salderingsregeling"],["While active the sell price equals the buy price.","Zolang actief is de terugleverprijs gelijk aan de inkoopprijs."]),m("tariff.netting_end","prices","text",["Netting ends on","Saldering eindigt op"],["First day without netting (NL: 2027-01-01).","Eerste dag zonder saldering (NL: 2027-01-01)."]),m("tariff.vat_rate","prices","percent",["VAT","Btw"],["VAT rate used in formulas.","Btw-tarief in formules."],{unit:"%",min:0,max:50,step:1}),m("tariff.energy_tax","prices","number",["Energy tax (excl. VAT)","Energiebelasting (excl. btw)"],["Used by the buy formula only. Enter the current rate yourself.","Alleen voor de inkoopformule. Vul zelf het actuele tarief in."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),m("tariff.buy_markup","prices","number",["Supplier markup buy (excl. VAT)","Leveranciersopslag inkoop (excl. btw)"],["Added to the market price in the buy formula.","Opgeteld bij de marktprijs in de inkoopformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),m("tariff.sell_markup","prices","number",["Markup sell (excl. VAT)","Opslag teruglevering (excl. btw)"],["Added to the market price in the sell formula.","Opgeteld bij de marktprijs in de terugleverformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),m("tariff.sell_vat","prices","boolean",["VAT on feed-in","Btw over teruglevering"],["Apply VAT in the sell formula.","Btw toepassen in de terugleverformule."]),m("tariff.sell_bonus_factor","prices","number",["Feed-in bonus factor","Terugleverbonusfactor"],["Multiplier for positive feed-in prices (e.g. 1.1).","Vermenigvuldiger voor positieve terugleverprijzen (bijv. 1,1)."],{min:.5,max:2,step:.01}),m("tariff.sell_fee","prices","number",["Feed-in costs","Terugleverkosten"],["Deducted from every sell price.","Afgetrokken van iedere terugleverprijs."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),m("tariff.battery_tax_correction","prices","number",["Battery tax correction","Belastingcorrectie thuisbatterij"],["Reserved for future storage tax rules; deducted from sell prices.","Gereserveerd voor toekomstige belastingregels; afgetrokken van terugleverprijzen."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),m("dess_check","advanced","boolean",["DESS conflict check","DESS-conflictcontrole"],["Never control while Victron Dynamic ESS is active.","Nooit aansturen zolang Victron Dynamic ESS actief is."]),m("max_sensor_age_s","advanced","number",["Maximum sensor age","Maximale leeftijd sensorgegevens"],["Older SoC readings block control (watchdog).","Oudere SoC-metingen blokkeren de aansturing (watchdog)."],{unit:"s",min:30,max:3600,step:10}),m("refresh_interval_s","advanced","number",["RAM setpoint refresh","RAM-setpoint verversen"],["How often an active temporary setpoint is rewritten.","Hoe vaak een actief tijdelijk setpoint opnieuw geschreven wordt."],{unit:"s",min:5,max:120,step:1}),m("setpoint_deadband_w","advanced","number",["Setpoint deadband","Setpoint-dode zone"],["Smaller changes are not written (prevents oscillation).","Kleinere wijzigingen worden niet geschreven (voorkomt oscillatie)."],{unit:"W",min:0,max:1e3,step:10}),m("readback_tolerance_w","advanced","number",["Feedback tolerance","Tolerantie terugmelding"],["Allowed difference between written and reported setpoint.","Toegestaan verschil tussen geschreven en teruggemeld setpoint."],{unit:"W",min:10,max:2e3,step:10}),m("max_write_failures","advanced","number",["Failures before blocking","Fouten voor blokkade"],["Consecutive write/feedback failures that stop active control.","Opeenvolgende schrijf-/terugmeldfouten die actieve aansturing stoppen."],{min:1,max:20,step:1}),m("notify_target","notifications","text",["Notification target","Notificatiedoel"],["A notify entity (notify.xxx) or notify service name (e.g. mobile_app_phone).","Een notify-entiteit (notify.xxx) of notify-dienstnaam (bijv. mobile_app_telefoon)."])],rt=[{key:"charge_start",en:"Charging started",nl:"Laden gestart"},{key:"charge_stop",en:"Charging stopped",nl:"Laden gestopt"},{key:"sell_start",en:"Selling started",nl:"Verkopen gestart"},{key:"sell_stop",en:"Selling stopped",nl:"Verkopen gestopt"},{key:"negative_price",en:"Negative prices",nl:"Negatieve prijzen"},{key:"max_soc_reached",en:"Maximum SoC reached",nl:"Maximale SoC bereikt"},{key:"min_sell_soc_reached",en:"Minimum sell SoC reached",nl:"Minimale verkoop-SoC bereikt"},{key:"sensor_unavailable",en:"Sensors unavailable",nl:"Sensoren onbeschikbaar"},{key:"communication_error",en:"Communication errors",nl:"Communicatiestoringen"},{key:"action_blocked",en:"Blocked actions",nl:"Geblokkeerde acties"},{key:"safety_issue",en:"Safety issues",nl:"Veiligheidsproblemen"},{key:"recovered",en:"Recovery after a fault",nl:"Herstel na storing"}];function it(n,e){return e.split(".").reduce((t,r)=>t?t[r]:void 0,n)}function nt(n,e){let t=e;return(n.type==="number"||n.type==="percent")&&(t=Number(e),n.type==="percent"&&(t=t/100),n.step!==void 0&&Number.isInteger(n.step)&&n.type==="number"&&(t=Math.round(t))),n.key.startsWith("tariff.")?{tariff:{[n.key.slice(7)]:t}}:{[n.key]:t}}var xe="2026.12.05";var kt=["overview","planning","settings","history","diagnostics"],st="victron_smart_ess",Y=class extends ${constructor(){super(...arguments);this._tab="overview";this._day="today";this._selected=null;this._error=null;this._message=null;this._period="day"}static getConfigElement(){return document.createElement("victron-smart-ess-card-editor")}static getStubConfig(){return{type:"custom:victron-smart-ess-card",view:"full"}}setConfig(t){if(!t)throw new Error("Invalid configuration");this._config={view:"full",...t},this._config.view&&this._config.view!=="full"&&(this._tab=this._config.view),this._resubscribe()}getCardSize(){return this._config?.view==="overview"?5:8}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}get uiLang(){return ie(this.hass?.locale?.language??this.hass?.language)}get loc(){return Ue(this.hass?.locale,this.uiLang,this._data?.time_zone??"UTC")}tr(t){return N(this.uiLang,t)}connectedCallback(){super.connectedCallback(),this._resubscribe()}disconnectedCallback(){super.disconnectedCallback(),this._unsubscribe()}updated(t){t.has("hass")&&this.hass&&!this._unsub&&this._resubscribe()}_unsubscribe(){this._unsub&&(this._unsub.then(t=>t()).catch(()=>{}),this._unsub=void 0)}_resubscribe(){!this.hass||!this._config||!this.isConnected||this._unsub&&this._subscribedEntry===(this._config.entry_id??"")||(this._unsubscribe(),this._subscribedEntry=this._config.entry_id??"",this._unsub=this.hass.connection.subscribeMessage(t=>{this._data=t,this._error=null},{type:`${st}/subscribe`,entry_id:this._config.entry_id||null}),this._unsub.catch(t=>{this._error=t?.message??this.tr("not_loaded"),this._unsub=void 0}))}async _ws(t,r={}){if(!this.hass||!this._data)return!1;try{return await this.hass.callWS({type:`${st}/${t}`,entry_id:this._data.entry_id,...r}),this._message=this.tr("saved"),setTimeout(()=>this._message=null,2500),!0}catch(i){let s=String(i?.message??i).split(",").map(a=>S(this.uiLang,a.trim())).join(", ");return this._message=`\u26A0 ${s}`,!1}}render(){let t=this._config?.view??"full",r=this._data,i=this._config?.title??r?.title??"Victron Smart ESS";return this._error&&!r?d`<ha-card><div class="pad muted">${this._error}</div></ha-card>`:r?d`
      <ha-card>
        <div class="header">
          <div class="title">${i}</div>
          ${r.settings.simulation?d`<span class="badge sim">${this.tr("simulation")}</span>`:u}
        </div>
        ${t==="full"?d`<div class="tabs" role="tablist">
              ${kt.map(s=>d`<button role="tab" aria-selected=${this._tab===s} class=${this._tab===s?"active":""} @click=${()=>this._tab=s}>
                  ${this.tr(`tab.${s}`)}
                </button>`)}
            </div>`:u}
        <div class="body">${this._renderTab(r)}</div>
        ${this._message?d`<div class="toast">${this._message}</div>`:u}
      </ha-card>
    `:d`<ha-card><div class="pad muted">${this.tr("loading")}</div></ha-card>`}_renderTab(t){switch(this._tab){case"planning":return this._renderPlanning(t);case"settings":return this._renderSettings(t);case"history":return this._renderHistory(t);case"diagnostics":return this._renderDiagnostics(t);default:return this._renderOverview(t)}}_metric(t,r,i=""){return d`<div class="metric ${i}"><span class="label">${t}</span><span class="value">${r}</span></div>`}_renderOverview(t){let r=t.readings??{},i=t.decision,s=this.uiLang,a=r.soc,o=t.settings,c=!(t.safety?.issues??[]).some(h=>["setpoint_entity_unavailable","write_failures","readback_mismatch","soc_stale"].includes(h.code)),l=We(t,this.loc,h=>this.tr(h)),g=t.plan?.days?.[0]?.expected_margin_eur,b=!!this.hass?.user?.is_admin,v=t.safety?.status??"ok",p=d`<span class="muted">–</span>`;return d`
      <div class="status ${i?.action??"idle"}">
        <div class="status-main">
          <span class="dot"></span>
          <span class="status-action">${this.tr(`action.${i?.action??"none"}`)}</span>
          <span class="muted">· ${this.tr(`mode.${o.control_mode}`)}</span>
        </div>
        <div class="status-reason">${i?S(s,i.reason):"\u2013"}</div>
        <div class="status-sub muted">
          ${this.tr("label.controller")}: ${this.tr(`controller.${i?.controller??"victron_ess"}`)} ·
          ${this.tr("label.setpoint")}: ${_(i?.setpoint_w??null,this.loc)}
          ${i?.blocked?.length?d` · ⚠ ${i.blocked.map(h=>S(s,h)).join(", ")}`:u}
        </div>
      </div>

      <div class="soc">
        <div class="soc-head">
          <span>${this.tr("label.soc")} <b class="soc-pct">${E(a,0,"%",this.loc)}</b></span>
          <span class="muted">${E(r.available_kwh,1,"",this.loc)} ${this.tr("label.of")} ${E(r.capacity_kwh,1,"kWh",this.loc)}</span>
        </div>
        <div class="bar"><div class="fill" style="width:${a??0}%"></div>
          <div class="mark" style="left:${o.min_sell_soc}%" title="min sell"></div>
          <div class="mark" style="left:${o.restart_charge_soc}%" title="restart"></div>
          <div class="mark max" style="left:${o.max_charge_soc}%" title="max"></div>
        </div>
        ${(r.soc_individual??[]).length?d`<div class="individual">${this.tr("label.individual")}:
              ${r.soc_individual.map((h,f)=>d`<span class="chip">#${f+1} ${E(h,0,"%",this.loc)}</span>`)}</div>`:u}
      </div>

      <section>
        <h3>${this.tr("section.now")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.battery_power"),_(r.battery_power_w,this.loc))}
          ${this._metric(this.tr("label.grid_power"),_(r.grid_power_w,this.loc))}
          ${this._metric(this.tr("label.pv_power"),_(r.pv_power_w,this.loc))}
          ${r.ev_power_w!==null&&r.ev_power_w!==void 0?this._metric(this.tr("label.ev_power"),_(r.ev_power_w,this.loc)):u}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.prices")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.buy"),x(t.prices?.current_buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(t.prices?.current_sell,this.loc))}
          ${this._metric(this.tr("label.next_charge"),t.next_charge?fe(t.next_charge.start,this.loc):p,"charge")}
          ${this._metric(this.tr("label.next_sell"),t.next_sell?fe(t.next_sell.start,this.loc):p,"sell")}
        </div>
        <div class="row-line">
          <span class="muted">${this.tr("label.margin")}</span>
          <b>${Ie(g,this.loc)}</b>
        </div>
      </section>

      <section>
        <h3>${this.tr("section.system")}</h3>
        <div class="chips">
          <span class="state ${v==="ok"?"good":v==="warning"?"warn":"bad"}">
            ${this.tr("label.safety")}: ${this.tr(`status.${v}`)}</span>
          <span class="state ${c?"good":"bad"}">
            ${this.tr("label.communication")}: ${c?this.tr("comm.ok"):this.tr("comm.problem")}</span>
        </div>
        <div class="limits">
          ${l.length?l.map(([h,f])=>d`<div class="row-line"><span class="muted">${h}</span><span>${f}</span></div>`):d`<div class="muted small">${this.tr("limit.none")}</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.control")}</h3>
        <div class="modebar" role="radiogroup">
          ${["auto","normal_ess","force_charge","force_sell","off"].map(h=>d`<button role="radio" aria-checked=${o.control_mode===h} class=${o.control_mode===h?"active":""}
              @click=${()=>this._ws("set_mode",{mode:h})}>${this.tr(`mode.${h}`)}</button>`)}
        </div>
        <div class="switches">
          ${["market_trading","auto_charge","auto_sell","simulation"].map(h=>d`<label class="switch-row">
              <span>${this.tr(`control.${h}`)}</span>
              <input type="checkbox" class="switch" role="switch" .checked=${!!o[h]} ?disabled=${!b}
                @change=${f=>this._ws("update_settings",{changes:{[h]:f.target.checked}})} />
            </label>`)}
        </div>
      </section>
    `}_visibleSlots(t){let r=t.plan?.slots??[];if(this._day==="both"||!r.length)return r;let i=t.plan?.days?.[0]?.date;return r.filter(s=>Ge(s.start,t.time_zone)===i==(this._day==="today"))}_renderPlanning(t){let r=this.uiLang,i=t.plan;if(!i||!i.slots.length)return d`<div class="muted pad">${this.tr("no_prices")}</div>`;let s=this._visibleSlots(t),a=this._day==="tomorrow"?1:0,o=this._day==="both"?null:i.days[a],c=i.slots.find(l=>H(l.start)===this._selected)??null;return d`
      <div class="segmented">
        ${["today","tomorrow","both"].map(l=>d`<button class=${this._day===l?"active":""} @click=${()=>this._day=l}>${this.tr(`label.${l}`)}</button>`)}
      </div>
      ${i.tomorrow_available?u:d`<div class="note">${this.tr("tomorrow_unavailable")}</div>`}
      ${s.length?d`<div class="chart-wrap">
            ${Ye({slots:s,now:t.now,threshold:t.settings.absolute_charge_price??null,selected:this._selected,executed:t.executed??{},socForecast:i.soc_forecast,loc:this.loc,onSelect:l=>this._selected=H(l.start)})}
          </div>
          <div class="legend">
            ${["charge","sell","idle","blocked","rejected"].map(l=>d`<span><i class="sw ${l}"></i>${this.tr(`legend.${l}`)}</span>`)}
            <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
            <span><i class="ln thr"></i>${this.tr("label.threshold")}</span>
            ${i.soc_forecast?d`<span><i class="ln soc"></i>${this.tr("label.forecast")}</span>`:u}
            <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
          </div>`:d`<div class="muted pad">${this.tr("tomorrow_unavailable")}</div>`}
      ${o?d`<div class="grid stats">
            ${this._metric(this.tr("label.avg_buy"),x(o.avg_buy,this.loc))}
            ${this._metric(this.tr("label.avg_sell"),x(o.avg_sell,this.loc))}
            ${this._metric(this.tr("label.min"),x(o.min_buy,this.loc))}
            ${this._metric(this.tr("label.max"),x(o.max_sell,this.loc))}
            ${this._metric(this.tr("label.charge_time"),`${o.charge_quarters*15/60} h`,"charge")}
            ${this._metric(this.tr("label.sell_time"),`${o.sell_quarters*15/60} h`,"sell")}
            ${this._metric(this.tr("label.margin"),o.expected_margin_eur===null?"\u2013":`\u20AC ${o.expected_margin_eur.toFixed(2)}`)}
          </div>`:u}
      ${c?this._renderSlotDetail(t,c):u}
      ${i.notes.filter(l=>l!=="tomorrow_prices_unavailable").map(l=>d`<div class="note">${S(r,l)}</div>`)}
    `}_renderSlotDetail(t,r){let i=this.uiLang,s=H(r.start),a=t.executed?.[s];return d`
      <div class="detail">
        <div class="detail-head">
          <b>${_e(r.start,this.loc)}–${_e(r.end,this.loc)}</b>
          <span class="pill ${r.action}">${this.tr("label.planned")}: ${this.tr(`action.${r.action}`)}</span>
          ${a?d`<span class="pill ${a}">${this.tr("label.executed")}: ${this.tr(`action.${a}`)}</span>`:u}
        </div>
        <div class="grid">
          ${this._metric(this.tr("label.buy"),x(r.buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(r.sell,this.loc))}
          ${this._metric(this.tr("label.power"),_(r.power_w,this.loc))}
          ${this._metric(this.tr("label.margin"),r.margin===null?"\u2013":`${x(r.margin,this.loc)}/kWh`)}
        </div>
        ${r.reasons.length?d`<div><span class="muted">${this.tr("label.why")}:</span> ${r.reasons.map(o=>S(i,o)).join(", ")}</div>`:u}
        ${r.rejected.length?d`<div class="warn"><span class="muted">${this.tr("label.blocked_by")}:</span> ${r.rejected.map(o=>S(i,o)).join(", ")}</div>`:u}
        ${!r.past&&this.hass?.user?.is_admin?d`<div class="override-row"><span class="muted">${this.tr("label.override")}:</span>
              ${["auto","charge","sell","idle","block"].map(o=>d`<button class=${(r.override??"auto")===o?"active":""} @click=${()=>this._ws("set_slot",{start:s,action:o})}>${this.tr(`override.${o}`)}</button>`)}</div>`:u}
      </div>
    `}_renderField(t,r){let i=this.uiLang,s=!!this.hass?.user?.is_admin,a=it(t.settings,r.key);r.type==="percent"&&typeof a=="number"&&(a=Math.round(a*1e3)/10);let o=l=>this._ws("update_settings",{changes:nt(r,l)}),c;return r.type==="boolean"?c=d`<input type="checkbox" .checked=${!!a} ?disabled=${!s} @change=${l=>o(l.target.checked)} />`:r.type==="select"?c=d`<select ?disabled=${!s} @change=${l=>o(l.target.value)}>
        ${(r.options??[]).map(l=>d`<option value=${l} ?selected=${l===a}>${et[l]?.[i]??l}</option>`)}
      </select>`:r.type==="text"?c=d`<input type="text" .value=${a??""} ?disabled=${!s} @change=${l=>o(l.target.value)} />`:c=d`<span class="num"><input type="number" .value=${String(a??"")} min=${r.min??""} max=${r.max??""} step=${r.step??"any"} ?disabled=${!s}
          @change=${l=>o(l.target.value)} />${r.unit?d`<span class="unit">${r.unit}</span>`:u}</span>`,d`<div class="field"><div><div class="flabel">${r.label[i]}</div><div class="fhelp">${r.help[i]}</div></div>${c}</div>`}_renderSettings(t){let r=this.uiLang,i=!!this.hass?.user?.is_admin,s=["strategy","battery","power","prices","advanced","notifications"],a=t.settings.charge_power_tiers??[],o=t.settings.blocked_windows??[];return d`
      ${i?u:d`<div class="note">${this.tr("admin_only")}</div>`}
      ${s.map(c=>d`<details class="group" ?open=${c==="strategy"}>
          <summary>${this.tr(`group.${c}`)}</summary>
          ${tt.filter(l=>l.group===c).map(l=>this._renderField(t,l))}
          ${c==="power"?this._renderTiers(a,i):u}
          ${c==="strategy"?this._renderWindows(o,i):u}
          ${c==="notifications"?rt.map(l=>d`<label class="toggle"><input type="checkbox" .checked=${!!t.settings.notify_events?.[l.key]} ?disabled=${!i}
                  @change=${g=>this._ws("update_settings",{changes:{notify_events:{...t.settings.notify_events,[l.key]:g.target.checked}}})} />
                  <span>${l[r]}</span></label>`):u}
        </details>`)}
      ${i?d`<div class="actions">
            <button @click=${()=>this._ws("reset_settings")}>${this.tr("reset")}</button>
            <button @click=${()=>this._ws("clear_overrides")}>${this.tr("clear_overrides")}</button>
          </div>`:u}
    `}_renderTiers(t,r){let i=this.uiLang,s=a=>this._ws("update_settings",{changes:{charge_power_tiers:a}});return d`<div class="field col">
      <div class="flabel">${i==="nl"?"Laadsetpoint bij lage/negatieve prijzen":"Charge setpoint at low/negative prices"}</div>
      <div class="fhelp">${i==="nl"?"Bij een prijs op of onder de grens wordt dit setpoint gebruikt (begrensd door installatielimieten).":"At or below the price, this setpoint is used (clamped to installation limits)."}</div>
      ${t.map((a,o)=>d`<div class="tier">
          ≤ <input type="number" step="0.01" .value=${String(a.max_price)} ?disabled=${!r}
            @change=${c=>s(t.map((l,g)=>g===o?{...l,max_price:Number(c.target.value)}:l))} /> €/kWh →
          <input type="number" step="100" .value=${String(a.power_w)} ?disabled=${!r}
            @change=${c=>s(t.map((l,g)=>g===o?{...l,power_w:Math.round(Number(c.target.value))}:l))} /> W
          ${r?d`<button class="icon" @click=${()=>s(t.filter((c,l)=>l!==o))}>✕</button>`:u}
        </div>`)}
      ${r?d`<button class="small" @click=${()=>s([...t,{max_price:-.2,power_w:t[t.length-1]?.power_w??8e3}])}>+</button>`:u}
    </div>`}_renderWindows(t,r){let i=this.uiLang,s=o=>this._ws("update_settings",{changes:{blocked_windows:o}}),a=(o,c,l)=>s(t.map((g,b)=>b===o?{...g,[c]:l}:g));return d`<div class="field col">
      <div class="flabel">${i==="nl"?"Geblokkeerde tijdvakken (dagelijks)":"Blocked time windows (daily)"}</div>
      ${t.map((o,c)=>d`<div class="tier">
          <input type="time" .value=${o.start} ?disabled=${!r} @change=${l=>a(c,"start",l.target.value)} /> –
          <input type="time" .value=${o.end} ?disabled=${!r} @change=${l=>a(c,"end",l.target.value)} />
          <select ?disabled=${!r} @change=${l=>a(c,"action",l.target.value)}>
            ${["all","charge","sell"].map(l=>d`<option value=${l} ?selected=${o.action===l}>${l==="all"?i==="nl"?"alles":"all":this.tr(`legend.${l}`)}</option>`)}
          </select>
          ${r?d`<button class="icon" @click=${()=>s(t.filter((l,g)=>g!==c))}>✕</button>`:u}
        </div>`)}
      ${r?d`<button class="small" @click=${()=>s([...t,{start:"17:00",end:"20:00",action:"charge"}])}>+</button>`:u}
    </div>`}_renderHistory(t){let r=Ke(t.history?.days??{},this._period).slice(-14).reverse(),i=t.limits.battery_capacity_kwh||0,s=["grid_import_kwh","grid_export_kwh","battery_charged_kwh","battery_discharged_kwh"],a=["import_cost_eur","export_revenue_eur"];return d`
      <div class="segmented">
        ${["day","week","month","year"].map(o=>d`<button class=${this._period===o?"active":""} @click=${()=>this._period=o}>${this.tr(`period.${o}`)}</button>`)}
      </div>
      <div class="note">${this.tr("history.note")}</div>
      ${r.length?d`<div class="table-wrap"><table>
            <thead>
              <tr><th></th>${s.map(o=>d`<th class="measured">${this.tr(`field.${o}`)}</th>`)}
              ${a.map(o=>d`<th class="calc">${this.tr(`field.${o}`)}</th>`)}
              <th class="calc">${this.tr("field.cycles")}</th></tr>
            </thead>
            <tbody>
              ${r.map(o=>d`<tr><td>${o.key}</td>
                  ${s.map(c=>d`<td>${E(o.values[c],1,"",this.loc)}</td>`)}
                  ${a.map(c=>d`<td>${E(o.values[c],2,"",this.loc)}</td>`)}
                  <td>${i?E((o.values.battery_discharged_kwh??0)/i,2,"",this.loc):"\u2013"}</td></tr>`)}
            </tbody></table></div>
          <div class="legend"><span><i class="sw measured"></i>${this.tr("history.measured")}</span><span><i class="sw calc"></i>${this.tr("history.calculated")}</span></div>`:d`<div class="muted pad">${this.tr("history.empty")}</div>`}
    `}_renderDiagnostics(t){let r=this.uiLang,i=t.actuator??{},s=async()=>{await navigator.clipboard?.writeText(JSON.stringify(t,null,2)),this._message=this.tr("diag.copied")};return d`
      <div class="grid">
        ${this._metric(this.tr("diag.version"),`${t.version} \xB7 card ${xe}`)}
        ${this._metric(this.tr("diag.method"),t.control_method)}
        ${this._metric(this.tr("diag.desired"),_(i.desired_w,this.loc))}
        ${this._metric(this.tr("diag.written"),_(i.written_w,this.loc))}
        ${this._metric(this.tr("diag.readback"),_(i.readback_w,this.loc))}
        ${this._metric(this.tr("diag.failures"),String(i.write_failures??0))}
        ${this._metric(this.tr("diag.mismatches"),String(i.readback_mismatches??0))}
        ${this._metric(this.tr("diag.dess"),t.readings?.dess_state??"\u2013")}
        ${this._metric(this.tr("diag.last_error"),i.last_error??t.last_error??this.tr("diag.none"))}
      </div>
      <h4>${this.tr("diag.decision")}</h4>
      <div class="mono">${t.decision?`${t.decision.action} \xB7 ${S(r,t.decision.reason)} \xB7 ${t.decision.controller} \xB7 ${t.decision.setpoint_w??"\u2013"} W`:"\u2013"}</div>
      <h4>${this.tr("diag.issues")}</h4>
      ${(t.safety?.issues??[]).length?d`<ul>${t.safety.issues.map(a=>d`<li class=${a.severity}>${S(r,a.code)} ${a.detail?d`<span class="muted">(${a.detail})</span>`:u} – ${a.severity}</li>`)}</ul>`:d`<div class="muted">${this.tr("diag.none")}</div>`}
      <h4>${this.tr("diag.prices")}</h4>
      <div class="mono">${t.provider} · ${t.prices?.entity_id} · ${t.prices?.count??0} quarters · ${t.prices?.buy_basis??"\u2013"} / ${t.prices?.sell_basis??"\u2013"}
        ${(t.prices?.errors??[]).length?d`<br />⚠ ${t.prices.errors.join(", ")}`:u}</div>
      <h4>${this.tr("diag.entities")}</h4>
      <div class="table-wrap"><table>
        <tbody>
          ${t.entities.map(a=>d`<tr class=${a.available?"":"bad"}><td>${a.role}</td><td class="mono">${a.entity_id}</td>
              <td>${a.state??"\u2013"} ${a.unit??""}</td><td>${a.age_s===null?"\u2013":`${a.age_s}s`}</td></tr>`)}
        </tbody></table></div>
      <div class="actions"><button @click=${s}>${this.tr("diag.copy")}</button></div>
      <div class="muted small">${this.tr("diag.download_hint")}</div>
    `}};Y.properties={hass:{attribute:!1},_config:{state:!0},_data:{state:!0},_tab:{state:!0},_day:{state:!0},_selected:{state:!0},_error:{state:!0},_message:{state:!0},_period:{state:!0}},Y.styles=U`
    :host {
      --vse-charge: var(--success-color, #2e7d32);
      --vse-sell: var(--warning-color, #ef6c00);
      --vse-sell-line: var(--error-color, #c62828);
      --vse-idle: var(--disabled-color, #9e9e9e);
      --vse-blocked: #f9a825;
      --vse-rejected: color-mix(in srgb, var(--disabled-color, #9e9e9e) 55%, transparent);
      --vse-soc: var(--info-color, #1e88e5);
      --vse-radius: var(--ha-card-border-radius, 12px);
    }
    ha-card { overflow: hidden; }
    .pad { padding: 16px; }
    .muted { color: var(--secondary-text-color); }
    .small { font-size: 0.8em; }
    .header { display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 12px 16px 4px; flex-wrap: wrap; }
    .title { font-size: 1.15em; font-weight: 500; }
    .badge { font-size: 0.75em; padding: 2px 8px; border-radius: 10px; }
    .badge.sim { background: color-mix(in srgb, var(--info-color, #1e88e5) 18%, transparent); color: var(--info-color, #1e88e5); }
    .tabs { display: flex; gap: 2px; padding: 0 8px; border-bottom: 1px solid var(--divider-color); overflow-x: auto; }
    .tabs button { background: none; border: none; padding: 10px 10px 8px; color: var(--secondary-text-color); cursor: pointer; border-bottom: 2px solid transparent; font: inherit; white-space: nowrap; }
    .tabs button.active { background: none; border-radius: 0; color: var(--primary-color); border-bottom-color: var(--primary-color); font-weight: 500; }
    .tabs button:not(.active):hover { color: var(--primary-text-color); }
    .body { padding: 12px 16px 16px; display: flex; flex-direction: column; gap: 12px; }
    .status { border-radius: var(--vse-radius); padding: 10px 12px; background: color-mix(in srgb, var(--vse-idle) 12%, transparent); }
    .status.charge { background: color-mix(in srgb, var(--vse-charge) 14%, transparent); }
    .status.sell { background: color-mix(in srgb, var(--vse-sell) 14%, transparent); }
    .status-main { display: flex; align-items: center; gap: 8px; font-size: 1.1em; }
    .status-action { font-weight: 600; }
    .dot { width: 10px; height: 10px; border-radius: 50%; background: var(--vse-idle); }
    .status.charge .dot { background: var(--vse-charge); }
    .status.sell .dot { background: var(--vse-sell); }
    .status-reason { margin-top: 2px; }
    .status-sub { font-size: 0.85em; margin-top: 2px; }
    .soc-head { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; margin-bottom: 6px; flex-wrap: wrap; }
    .soc-pct { font-size: 1.15em; margin-left: 4px; }
    section { display: flex; flex-direction: column; gap: 6px; }
    section h3 { margin: 4px 0 0; font-size: 0.78em; font-weight: 500; text-transform: uppercase; letter-spacing: 0.06em; color: var(--secondary-text-color); }
    .grid.flow { grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); }
    .row-line { display: flex; justify-content: space-between; gap: 12px; padding: 4px 2px; font-size: 0.92em; }
    .limits .row-line + .row-line { border-top: 1px solid var(--divider-color); }
    .chips { display: flex; flex-wrap: wrap; gap: 6px; }
    .state { font-size: 0.85em; padding: 3px 10px; border-radius: 12px; display: inline-flex; align-items: center; gap: 6px; }
    .state::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: currentColor; }
    .state.good { color: var(--vse-charge); background: color-mix(in srgb, var(--vse-charge) 14%, transparent); }
    .state.warn { color: var(--vse-blocked); background: color-mix(in srgb, var(--vse-blocked) 16%, transparent); }
    .state.bad { color: var(--error-color, #c62828); background: color-mix(in srgb, var(--error-color, #c62828) 14%, transparent); }
    .modebar { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); border: 1px solid var(--divider-color); border-radius: 10px; overflow: hidden; }
    .modebar button { border: none; border-radius: 0; padding: 8px 4px; background: none; font-size: 0.85em; line-height: 1.2; white-space: normal; }
    .modebar button + button { border-left: 1px solid var(--divider-color); }
    .modebar button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); }
    .switches { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 0 16px; }
    .switch-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 6px 2px; cursor: pointer; }
    input.switch { appearance: none; -webkit-appearance: none; flex: none; width: 36px; height: 20px; margin: 0; border-radius: 10px; background: var(--disabled-color, #9e9e9e); position: relative; cursor: pointer; transition: background 0.2s; }
    input.switch::after { content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: #fff; transition: transform 0.2s; }
    input.switch:checked { background: var(--primary-color); }
    input.switch:checked::after { transform: translateX(16px); }
    input.switch:disabled { opacity: 0.5; cursor: default; }
    .bar { position: relative; height: 12px; border-radius: 6px; background: var(--divider-color); overflow: hidden; }
    .fill { height: 100%; background: var(--vse-charge); transition: width 0.4s; }
    .mark { position: absolute; top: 0; width: 2px; height: 100%; background: var(--primary-text-color); opacity: 0.35; }
    .mark.max { opacity: 0.6; }
    .individual { margin-top: 6px; font-size: 0.85em; display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .chip { padding: 1px 6px; border-radius: 8px; background: var(--secondary-background-color); }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(140px, 1fr)); gap: 6px 12px; }
    .metric { display: flex; flex-direction: column; padding: 6px 8px; border-radius: 8px; background: var(--secondary-background-color, rgba(127,127,127,0.08)); min-width: 0; }
    .metric .label { font-size: 0.75em; color: var(--secondary-text-color); }
    .metric .value { font-weight: 500; overflow: hidden; text-overflow: ellipsis; }
    .metric.charge .value { color: var(--vse-charge); }
    .metric.sell .value { color: var(--vse-sell); }
    .metric.safety-blocked .value, .metric.safety-trading_blocked .value { color: var(--error-color, #c62828); }
    .metric.safety-warning .value { color: var(--vse-blocked); }
    .controls { display: flex; flex-direction: column; gap: 8px; }
    .modes, .segmented, .override-row, .actions { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
    button { font: inherit; font-size: 0.9em; cursor: pointer; border-radius: 16px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); padding: 4px 12px; }
    button.active { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
    button.icon, button.small { padding: 2px 8px; }
    .toggles { display: flex; flex-wrap: wrap; gap: 4px 16px; }
    .toggle { display: inline-flex; align-items: center; gap: 6px; cursor: pointer; }
    .note { font-size: 0.85em; padding: 6px 10px; border-radius: 8px; background: color-mix(in srgb, var(--vse-blocked) 16%, transparent); }
    .chart-wrap { width: 100%; overflow-x: auto; }
    .chart { width: 100%; min-width: 480px; height: 220px; display: block; }
    .chart .grid { stroke: var(--divider-color); stroke-width: 0.5; }
    .chart .grid.zero { stroke: var(--secondary-text-color); stroke-width: 1; }
    .chart .tick { font-size: 9px; fill: var(--secondary-text-color); }
    .chart .threshold { stroke: var(--vse-charge); stroke-dasharray: 3 3; stroke-width: 1; }
    .chart .now { stroke: var(--primary-text-color); stroke-width: 1.2; }
    .chart .slot { cursor: pointer; }
    .chart .slot .hit { fill: transparent; }
    .chart .slot:hover .hit, .chart .slot.selected .hit { fill: color-mix(in srgb, var(--primary-color) 15%, transparent); }
    .chart .slot.past { opacity: 0.45; }
    .chart .override { fill: var(--primary-color); }
    .legend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 0.78em; color: var(--secondary-text-color); }
    .legend span { display: inline-flex; align-items: center; gap: 4px; }
    .sw { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
    .sw.charge { background: var(--vse-charge); } .sw.sell { background: var(--vse-sell); } .sw.idle { background: var(--vse-idle); }
    .sw.blocked { background: var(--vse-blocked); } .sw.rejected { background: var(--vse-rejected); }
    .sw.exec { height: 4px; background: var(--primary-text-color); }
    .sw.measured { background: var(--vse-charge); } .sw.calc { background: var(--vse-soc); }
    .ln { width: 14px; height: 0; border-top: 2px solid; display: inline-block; }
    .ln.sell { border-color: var(--vse-sell-line); } .ln.thr { border-color: var(--vse-charge); border-top-style: dashed; } .ln.soc { border-color: var(--vse-soc); border-top-style: dashed; }
    .detail { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 10px; display: flex; flex-direction: column; gap: 8px; }
    .detail-head { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .pill { font-size: 0.8em; padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color); }
    .pill.charge { background: color-mix(in srgb, var(--vse-charge) 20%, transparent); }
    .pill.sell { background: color-mix(in srgb, var(--vse-sell) 20%, transparent); }
    .warn { color: var(--vse-sell); }
    details.group { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 4px 10px; }
    details.group summary { cursor: pointer; font-weight: 500; padding: 6px 0; }
    .field { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 6px 0; border-top: 1px solid var(--divider-color); }
    .field.col { flex-direction: column; align-items: stretch; }
    .flabel { font-size: 0.95em; }
    .fhelp { font-size: 0.78em; color: var(--secondary-text-color); }
    .num { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
    .unit { font-size: 0.8em; color: var(--secondary-text-color); }
    input[type="number"], input[type="text"], input[type="time"], select { font: inherit; padding: 4px 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
    input[type="number"] { width: 90px; }
    .tier { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: 0.85em; }
    th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--divider-color); }
    th.measured { border-top: 3px solid var(--vse-charge); } th.calc { border-top: 3px solid var(--vse-soc); }
    tr.bad td { color: var(--error-color, #c62828); }
    .mono { font-family: var(--code-font-family, monospace); font-size: 0.85em; word-break: break-all; }
    h4 { margin: 4px 0 0; font-weight: 500; }
    ul { margin: 0; padding-left: 18px; }
    li.block_all { color: var(--error-color, #c62828); } li.block_trading { color: var(--vse-sell); }
    .toast { position: sticky; bottom: 0; padding: 6px 16px; background: var(--secondary-background-color); font-size: 0.85em; }
    @media (max-width: 480px) { .body { padding: 10px; } .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .modebar button { font-size: 0.8em; padding: 8px 2px; } }
  `;customElements.get("victron-smart-ess-card")||customElements.define("victron-smart-ess-card",Y);window.customCards=window.customCards||[];window.customCards.some(n=>n.type==="victron-smart-ess-card")||window.customCards.push({type:"victron-smart-ess-card",name:"Victron Smart ESS",description:"Price-aware Victron ESS control: overview, planning, settings, history and diagnostics.",preview:!1,documentationURL:"https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/dashboard.md"});console.info(`%c VICTRON-SMART-ESS-CARD %c ${xe} `,"background:#2e7d32;color:#fff","");export{Y as VictronSmartEssCard};
/*! Bundled license information:

@lit/reactive-element/css-tag.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

@lit/reactive-element/reactive-element.js:
lit-html/lit-html.js:
lit-element/lit-element.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)

lit-html/is-server.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   * SPDX-License-Identifier: BSD-3-Clause
   *)
*/
