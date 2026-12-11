var te=globalThis,re=te.ShadowRoot&&(te.ShadyCSS===void 0||te.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,de=Symbol(),Me=new WeakMap,W=class{constructor(t,e,r){if(this._$cssResult$=!0,r!==de)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(re&&t===void 0){let r=e!==void 0&&e.length===1;r&&(t=Me.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),r&&Me.set(e,t))}return t}toString(){return this.cssText}},Pe=n=>new W(typeof n=="string"?n:n+"",void 0,de),F=(n,...t)=>{let e=n.length===1?n[0]:t.reduce((r,i,a)=>r+(s=>{if(s._$cssResult$===!0)return s.cssText;if(typeof s=="number")return s;throw Error("Value passed to 'css' function must be a 'css' function result: "+s+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(i)+n[a+1],n[0]);return new W(e,n,de)},Le=(n,t)=>{if(re)n.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let r=document.createElement("style"),i=te.litNonce;i!==void 0&&r.setAttribute("nonce",i),r.textContent=e.cssText,n.appendChild(r)}},pe=re?n=>n:n=>n instanceof CSSStyleSheet?(t=>{let e="";for(let r of t.cssRules)e+=r.cssText;return Pe(e)})(n):n;var{is:ft,defineProperty:yt,getOwnPropertyDescriptor:wt,getOwnPropertyNames:$t,getOwnPropertySymbols:xt,getPrototypeOf:kt}=Object,ie=globalThis,Re=ie.trustedTypes,St=Re?Re.emptyScript:"",At=ie.reactiveElementPolyfillSupport,B=(n,t)=>n,he={toAttribute(n,t){switch(t){case Boolean:n=n?St:null;break;case Object:case Array:n=n==null?n:JSON.stringify(n)}return n},fromAttribute(n,t){let e=n;switch(t){case Boolean:e=n!==null;break;case Number:e=n===null?null:Number(n);break;case Object:case Array:try{e=JSON.parse(n)}catch{e=null}}return e}},De=(n,t)=>!ft(n,t),ze={attribute:!0,type:String,converter:he,reflect:!1,useDefault:!1,hasChanged:De};Symbol.metadata??=Symbol("metadata"),ie.litPropertyMetadata??=new WeakMap;var E=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=ze){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let r=Symbol(),i=this.getPropertyDescriptor(t,r,e);i!==void 0&&yt(this.prototype,t,i)}}static getPropertyDescriptor(t,e,r){let{get:i,set:a}=wt(this.prototype,t)??{get(){return this[e]},set(s){this[e]=s}};return{get:i,set(s){let l=i?.call(this);a?.call(this,s),this.requestUpdate(t,l,r)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??ze}static _$Ei(){if(this.hasOwnProperty(B("elementProperties")))return;let t=kt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(B("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(B("properties"))){let e=this.properties,r=[...$t(e),...xt(e)];for(let i of r)this.createProperty(i,e[i])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[r,i]of e)this.elementProperties.set(r,i)}this._$Eh=new Map;for(let[e,r]of this.elementProperties){let i=this._$Eu(e,r);i!==void 0&&this._$Eh.set(i,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let r=new Set(t.flat(1/0).reverse());for(let i of r)e.unshift(pe(i))}else t!==void 0&&e.push(pe(t));return e}static _$Eu(t,e){let r=e.attribute;return r===!1?void 0:typeof r=="string"?r:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let r of e.keys())this.hasOwnProperty(r)&&(t.set(r,this[r]),delete this[r]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Le(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,r){this._$AK(t,r)}_$ET(t,e){let r=this.constructor.elementProperties.get(t),i=this.constructor._$Eu(t,r);if(i!==void 0&&r.reflect===!0){let a=(r.converter?.toAttribute!==void 0?r.converter:he).toAttribute(e,r.type);this._$Em=t,a==null?this.removeAttribute(i):this.setAttribute(i,a),this._$Em=null}}_$AK(t,e){let r=this.constructor,i=r._$Eh.get(t);if(i!==void 0&&this._$Em!==i){let a=r.getPropertyOptions(i),s=typeof a.converter=="function"?{fromAttribute:a.converter}:a.converter?.fromAttribute!==void 0?a.converter:he;this._$Em=i;let l=s.fromAttribute(e,a.type);this[i]=l??this._$Ej?.get(i)??l,this._$Em=null}}requestUpdate(t,e,r,i=!1,a){if(t!==void 0){let s=this.constructor;if(i===!1&&(a=this[t]),r??=s.getPropertyOptions(t),!((r.hasChanged??De)(a,e)||r.useDefault&&r.reflect&&a===this._$Ej?.get(t)&&!this.hasAttribute(s._$Eu(t,r))))return;this.C(t,e,r)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:r,reflect:i,wrapped:a},s){r&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,s??e??this[t]),a!==!0||s!==void 0)||(this._$AL.has(t)||(this.hasUpdated||r||(e=void 0),this._$AL.set(t,e)),i===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[i,a]of this._$Ep)this[i]=a;this._$Ep=void 0}let r=this.constructor.elementProperties;if(r.size>0)for(let[i,a]of r){let{wrapped:s}=a,l=this[i];s!==!0||this._$AL.has(i)||l===void 0||this.C(i,void 0,a,l)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(r=>r.hostUpdate?.()),this.update(e)):this._$EM()}catch(r){throw t=!1,this._$EM(),r}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};E.elementStyles=[],E.shadowRootOptions={mode:"open"},E[B("elementProperties")]=new Map,E[B("finalized")]=new Map,At?.({ReactiveElement:E}),(ie.reactiveElementVersions??=[]).push("2.1.2");var fe=globalThis,Oe=n=>n,ne=fe.trustedTypes,He=ne?ne.createPolicy("lit-html",{createHTML:n=>n}):void 0,Be="$lit$",M=`lit$${Math.random().toFixed(9).slice(2)}$`,qe="?"+M,Ct=`<${qe}>`,O=document,G=()=>O.createComment(""),Z=n=>n===null||typeof n!="object"&&typeof n!="function",ye=Array.isArray,Et=n=>ye(n)||typeof n?.[Symbol.iterator]=="function",ue=`[ 	
\f\r]`,q=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,Ve=/-->/g,Ie=/>/g,z=RegExp(`>|${ue}(?:([^\\s"'>=/]+)(${ue}*=${ue}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Ue=/'/g,We=/"/g,Ge=/^(?:script|style|textarea|title)$/i,we=n=>(t,...e)=>({_$litType$:n,strings:t,values:e}),d=we(1),S=we(2),Gt=we(3),H=Symbol.for("lit-noChange"),u=Symbol.for("lit-nothing"),Fe=new WeakMap,D=O.createTreeWalker(O,129);function Ze(n,t){if(!ye(n)||!n.hasOwnProperty("raw"))throw Error("invalid template strings array");return He!==void 0?He.createHTML(t):t}var Tt=(n,t)=>{let e=n.length-1,r=[],i,a=t===2?"<svg>":t===3?"<math>":"",s=q;for(let l=0;l<e;l++){let o=n[l],c,p,h=-1,m=0;for(;m<o.length&&(s.lastIndex=m,p=s.exec(o),p!==null);)m=s.lastIndex,s===q?p[1]==="!--"?s=Ve:p[1]!==void 0?s=Ie:p[2]!==void 0?(Ge.test(p[2])&&(i=RegExp("</"+p[2],"g")),s=z):p[3]!==void 0&&(s=z):s===z?p[0]===">"?(s=i??q,h=-1):p[1]===void 0?h=-2:(h=s.lastIndex-p[2].length,c=p[1],s=p[3]===void 0?z:p[3]==='"'?We:Ue):s===We||s===Ue?s=z:s===Ve||s===Ie?s=q:(s=z,i=void 0);let v=s===z&&n[l+1].startsWith("/>")?" ":"";a+=s===q?o+Ct:h>=0?(r.push(c),o.slice(0,h)+Be+o.slice(h)+M+v):o+M+(h===-2?l:v)}return[Ze(n,a+(n[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),r]},K=class n{constructor({strings:t,_$litType$:e},r){let i;this.parts=[];let a=0,s=0,l=t.length-1,o=this.parts,[c,p]=Tt(t,e);if(this.el=n.createElement(c,r),D.currentNode=this.el.content,e===2||e===3){let h=this.el.content.firstChild;h.replaceWith(...h.childNodes)}for(;(i=D.nextNode())!==null&&o.length<l;){if(i.nodeType===1){if(i.hasAttributes())for(let h of i.getAttributeNames())if(h.endsWith(Be)){let m=p[s++],v=i.getAttribute(h).split(M),w=/([.?@])?(.*)/.exec(m);o.push({type:1,index:a,name:w[2],strings:v,ctor:w[1]==="."?me:w[1]==="?"?be:w[1]==="@"?_e:I}),i.removeAttribute(h)}else h.startsWith(M)&&(o.push({type:6,index:a}),i.removeAttribute(h));if(Ge.test(i.tagName)){let h=i.textContent.split(M),m=h.length-1;if(m>0){i.textContent=ne?ne.emptyScript:"";for(let v=0;v<m;v++)i.append(h[v],G()),D.nextNode(),o.push({type:2,index:++a});i.append(h[m],G())}}}else if(i.nodeType===8)if(i.data===qe)o.push({type:2,index:a});else{let h=-1;for(;(h=i.data.indexOf(M,h+1))!==-1;)o.push({type:7,index:a}),h+=M.length-1}a++}}static createElement(t,e){let r=O.createElement("template");return r.innerHTML=t,r}};function V(n,t,e=n,r){if(t===H)return t;let i=r!==void 0?e._$Co?.[r]:e._$Cl,a=Z(t)?void 0:t._$litDirective$;return i?.constructor!==a&&(i?._$AO?.(!1),a===void 0?i=void 0:(i=new a(n),i._$AT(n,e,r)),r!==void 0?(e._$Co??=[])[r]=i:e._$Cl=i),i!==void 0&&(t=V(n,i._$AS(n,t.values),i,r)),t}var ge=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:r}=this._$AD,i=(t?.creationScope??O).importNode(e,!0);D.currentNode=i;let a=D.nextNode(),s=0,l=0,o=r[0];for(;o!==void 0;){if(s===o.index){let c;o.type===2?c=new X(a,a.nextSibling,this,t):o.type===1?c=new o.ctor(a,o.name,o.strings,this,t):o.type===6&&(c=new ve(a,this,t)),this._$AV.push(c),o=r[++l]}s!==o?.index&&(a=D.nextNode(),s++)}return D.currentNode=O,i}p(t){let e=0;for(let r of this._$AV)r!==void 0&&(r.strings!==void 0?(r._$AI(t,r,e),e+=r.strings.length-2):r._$AI(t[e])),e++}},X=class n{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,r,i){this.type=2,this._$AH=u,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=r,this.options=i,this._$Cv=i?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=V(this,t,e),Z(t)?t===u||t==null||t===""?(this._$AH!==u&&this._$AR(),this._$AH=u):t!==this._$AH&&t!==H&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):Et(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==u&&Z(this._$AH)?this._$AA.nextSibling.data=t:this.T(O.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:r}=t,i=typeof r=="number"?this._$AC(t):(r.el===void 0&&(r.el=K.createElement(Ze(r.h,r.h[0]),this.options)),r);if(this._$AH?._$AD===i)this._$AH.p(e);else{let a=new ge(i,this),s=a.u(this.options);a.p(e),this.T(s),this._$AH=a}}_$AC(t){let e=Fe.get(t.strings);return e===void 0&&Fe.set(t.strings,e=new K(t)),e}k(t){ye(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,r,i=0;for(let a of t)i===e.length?e.push(r=new n(this.O(G()),this.O(G()),this,this.options)):r=e[i],r._$AI(a),i++;i<e.length&&(this._$AR(r&&r._$AB.nextSibling,i),e.length=i)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let r=Oe(t).nextSibling;Oe(t).remove(),t=r}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},I=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,r,i,a){this.type=1,this._$AH=u,this._$AN=void 0,this.element=t,this.name=e,this._$AM=i,this.options=a,r.length>2||r[0]!==""||r[1]!==""?(this._$AH=Array(r.length-1).fill(new String),this.strings=r):this._$AH=u}_$AI(t,e=this,r,i){let a=this.strings,s=!1;if(a===void 0)t=V(this,t,e,0),s=!Z(t)||t!==this._$AH&&t!==H,s&&(this._$AH=t);else{let l=t,o,c;for(t=a[0],o=0;o<a.length-1;o++)c=V(this,l[r+o],e,o),c===H&&(c=this._$AH[o]),s||=!Z(c)||c!==this._$AH[o],c===u?t=u:t!==u&&(t+=(c??"")+a[o+1]),this._$AH[o]=c}s&&!i&&this.j(t)}j(t){t===u?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},me=class extends I{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===u?void 0:t}},be=class extends I{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==u)}},_e=class extends I{constructor(t,e,r,i,a){super(t,e,r,i,a),this.type=5}_$AI(t,e=this){if((t=V(this,t,e,0)??u)===H)return;let r=this._$AH,i=t===u&&r!==u||t.capture!==r.capture||t.once!==r.once||t.passive!==r.passive,a=t!==u&&(r===u||i);i&&this.element.removeEventListener(this.name,this,r),a&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},ve=class{constructor(t,e,r){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=r}get _$AU(){return this._$AM._$AU}_$AI(t){V(this,t)}};var jt=fe.litHtmlPolyfillSupport;jt?.(K,X),(fe.litHtmlVersions??=[]).push("3.3.3");var Ke=(n,t,e)=>{let r=e?.renderBefore??t,i=r._$litPart$;if(i===void 0){let a=e?.renderBefore??null;r._$litPart$=i=new X(t.insertBefore(G(),a),a,void 0,e??{})}return i._$AI(n),i};var $e=globalThis,A=class extends E{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=Ke(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return H}};A._$litElement$=!0,A.finalized=!0,$e.litElementHydrateSupport?.({LitElement:A});var Nt=$e.litElementPolyfillSupport;Nt?.({LitElement:A});($e.litElementVersions??=[]).push("4.2.2");function Mt(){let n=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return n==="h11"||n==="h12"?"h12":"h23"}function Xe(n,t,e){let r=n?.language||t||"en",i={language:r,system:void 0,comma_decimal:"en-US",decimal_comma:"de",space_comma:"fr",none:r},a=n?.number_format??"language",s=n?.time_format??"language",l;s==="12"?l="h12":s==="24"?l="h23":s==="system"&&(l=Mt());let o=n?.time_zone==="local"?Intl.DateTimeFormat().resolvedOptions().timeZone:e;return{lang:r,numberLocale:a in i?i[a]:r,grouping:a!=="none",hourCycle:l,timeZone:o||e}}function ae(n){return n&&typeof n=="object"?n:{lang:n||"en",numberLocale:n||"en",grouping:!0,hourCycle:void 0,timeZone:"UTC"}}function U(n,t,e){let r=ae(t);return n.toLocaleString(r.numberLocale,{...e,useGrouping:r.grouping})}function x(n,t="en"){return n==null||Number.isNaN(n)?"\u2013":`\u20AC ${U(n,t,{minimumFractionDigits:3,maximumFractionDigits:3})}`}function y(n,t="en"){return n==null||Number.isNaN(n)?"\u2013":Math.abs(n)>=1e3?`${U(n/1e3,t,{maximumFractionDigits:2})} kW`:`${U(Math.round(n),t,{})} W`}function se(n,t="en"){return n==null||Number.isNaN(n)?"\u2013":`\u20AC ${U(n,t,{minimumFractionDigits:2,maximumFractionDigits:2})}`}function Ye(n,t,e){let r=[],i=n.limits?.max_grid_import_w,a=n.limits?.max_grid_export_w,s=n.readings?.bms_charge_limit_w,l=n.readings?.max_feed_in_w;return i&&r.push([e("limit.import"),y(i,t)]),a&&r.push([e("limit.export"),y(a,t)]),s&&r.push([e("limit.bms"),y(s,t)]),typeof l=="number"&&!Number.isNaN(l)&&r.push([e("limit.feed_in"),l<0?e("limit.unlimited"):y(l,t)]),r}function P(n,t=1,e="",r="en"){if(n==null||Number.isNaN(n))return"\u2013";let i=U(n,r,{maximumFractionDigits:t,minimumFractionDigits:0});return e?`${i} ${e}`:i}function Je(n){return{hour:"2-digit",minute:"2-digit",timeZone:n.timeZone,...n.hourCycle?{hourCycle:n.hourCycle}:{}}}function xe(n,t){return n?new Date(n).toLocaleTimeString(t.lang,Je(t)):"\u2013"}function ke(n,t){return n?new Date(n).toLocaleString(t.lang,{weekday:"short",...Je(t)}):"\u2013"}function Qe(n,t){return new Date(n).toLocaleTimeString(t.lang,{hour:t.hourCycle==="h23"?"2-digit":"numeric",timeZone:t.timeZone,...t.hourCycle?{hourCycle:t.hourCycle}:{}})}function et(n,t){let e=new Intl.DateTimeFormat("en-CA",{timeZone:t,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(n)),r=i=>e.find(a=>a.type===i)?.value??"";return`${r("year")}-${r("month")}-${r("day")}`}function T(n){return new Date(n).toISOString().replace(".000Z","+00:00")}function tt(n,t=[]){let e=n.flatMap(s=>[s.buy,s.sell]).filter(s=>s!=null).concat(t);if(!e.length)return{min:0,max:.5};let r=Math.min(0,...e),i=Math.max(0,...e),a=(i-r)*.08||.05;return r=r<0?r-a:0,i=i+a,{min:r,max:i}}function rt(n,t,e){return e-(n-t.min)/(t.max-t.min)*e}function it(n,t){let e=new Map;for(let[r,i]of Object.entries(n)){let a=Pt(r,t),s=e.get(a)??{};for(let[l,o]of Object.entries(i))s[l]=(s[l]??0)+(o??0);e.set(a,s)}return[...e.entries()].sort(([r],[i])=>r.localeCompare(i)).map(([r,i])=>({key:r,values:i}))}function Pt(n,t){if(t==="day")return n;if(t==="month")return n.slice(0,7);if(t==="year")return n.slice(0,4);let e=new Date(`${n}T12:00:00Z`),r=(e.getUTCDay()+6)%7;e.setUTCDate(e.getUTCDate()-r+3);let i=new Date(Date.UTC(e.getUTCFullYear(),0,4)),a=1+Math.round(((e.getTime()-i.getTime())/864e5-3+(i.getUTCDay()+6)%7)/7);return`${e.getUTCFullYear()}-W${String(a).padStart(2,"0")}`}function nt(n){return n.action==="charge"?"charge":n.action==="sell"?"sell":n.rejected.some(t=>t==="manual_block"||t==="blocked_window")?"blocked":n.candidate&&n.rejected.length?"rejected":"idle"}function at(n,t,e="en"){return U(n,e,{minimumFractionDigits:t,maximumFractionDigits:t})}function Se(n,t="en"){let e=Math.max(0,Math.round(n*15)),r=Math.floor(e/60),i=e%60,a=ae(t).lang.startsWith("nl")?"u":"h";return r?i?`${r} ${a} ${i} min`:`${r} ${a}`:`${i} min`}function Ae(n,t,e="en"){let r=ae(e);if(t==="day")return new Date(`${n}T12:00:00Z`).toLocaleDateString(r.lang,{weekday:"short",day:"numeric",month:"short",timeZone:"UTC"});if(t==="week"){let[i,a]=n.split("-W");return`wk ${Number(a)} \xB7 ${i}`}return t==="month"?new Date(`${n}-15T12:00:00Z`).toLocaleDateString(r.lang,{month:"short",year:"numeric",timeZone:"UTC"}):n}function st(n,t="en"){let e=new Date(`${n}T12:00:00Z`);return Number.isNaN(e.getTime())?n:e.toLocaleDateString(ae(t).lang,{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"})}function ot(n,t=38){for(let e of[1,2,3,6,12])if(n*4*e>=t)return e;return 24}var Lt=170,Rt=320,j=34,zt=2,Ce=5,Ee={charge:"var(--vse-charge)",sell:"var(--vse-sell)",idle:"var(--vse-idle)",blocked:"var(--vse-blocked)",rejected:"var(--vse-rejected)"};function Dt(n){return Math.min(Rt,Math.max(Lt,Math.round(n*.42)))}function Ot(n,t,e){let r=(t-j-4)/Math.max(e,1);return Math.min(e-1,Math.max(0,Math.floor((n-j)/r)))}function Ht(n){let t=n.max-n.min,e=t>.8?.2:t>.4?.1:t>.2?.05:.02,r=[];for(let i=Math.ceil(n.min/e)*e;i<=n.max+1e-9;i+=e)r.push(Math.round(i*1e3)/1e3);return r}function lt(n){let{slots:t}=n,e=Math.max(t.length,1),r=Math.max(zt,(Math.max(n.width,200)-j-4)/e),i=r>=4?1:.5,a=Math.max(r-i,1),s=j+e*r+4,l=Dt(s),o=tt(t,n.threshold!==null?[n.threshold]:[]),c=g=>rt(g,o,l),p=c(0),h=n.now?Date.parse(n.now):Date.now(),m=g=>j+g*r,v=t.map((g,f)=>g.sell===null?null:`${m(f)+a/2},${c(g.sell)}`).filter(Boolean).join(" "),w=null;t.forEach((g,f)=>{let k=Date.parse(g.start),$=Date.parse(g.end);h>=k&&h<$&&(w=m(f)+(h-k)/($-k)*a)});let _=ot(r),R=new Intl.DateTimeFormat("en-GB",{hour:"2-digit",minute:"2-digit",hourCycle:"h23",timeZone:n.loc.timeZone}),bt=t.map((g,f)=>({i:f,hm:R.format(new Date(g.start)),label:Qe(g.start,n.loc)})).filter(({hm:g})=>g.endsWith(":00")&&Number(g.slice(0,2))%_===0),je=null;if(n.socForecast&&n.socForecast.length>1&&t.length){let g=Date.parse(t[0].start),f=Date.parse(t[t.length-1].end),k=f-g,$=n.socForecast.map(([ce,ee])=>{let N=Date.parse(ce);return N<g||N>f?null:`${j+(N-g)/k*(e*r)},${l-ee/100*l}`}).filter(Boolean).join(" ");je=S`<polyline points=${$} fill="none" stroke="var(--vse-soc)" stroke-width="1.5" stroke-dasharray="4 3" />`}let Ne=g=>{let k=g.currentTarget.getBoundingClientRect();if(!k.width)return;let $=Ot((g.clientX-k.left)*s/k.width,s,e);t[$]&&t[$].buy!==null&&n.selected!==T(t[$].start)&&n.onSelect(t[$])},_t=g=>{g.currentTarget.setPointerCapture?.(g.pointerId),Ne(g)},vt=g=>{g.buttons&&Ne(g)};return S`
    <svg viewBox="0 0 ${s} ${l+26}" width=${s} height=${l+26} class="chart" role="img"
      @pointerdown=${_t} @pointermove=${vt}>
      ${Ht(o).map(g=>S`
          <line x1=${j} x2=${s} y1=${c(g)} y2=${c(g)} class="grid ${g===0?"zero":""}" />
          <text x=${j-4} y=${c(g)+3} class="tick" text-anchor="end">${at(g,2,n.loc)}</text>`)}
      ${t.map((g,f)=>{if(g.buy===null)return null;let k=nt(g),$=Math.min(c(g.buy),p),ce=Math.max(Math.abs(c(g.buy)-p),1),ee=T(g.start),N=n.executed[ee];return S`
          <g class="slot ${g.past?"past":""} ${n.selected===ee?"selected":""}">
            <rect x=${m(f)-i/2} y="0" width=${a+i} height=${l+Ce+4} class="hit" />
            <rect x=${m(f)} y=${$} width=${a} height=${ce} fill=${Ee[k]} rx="1" />
            ${g.override?S`<circle cx=${m(f)+a/2} cy=${$-4} r="2" class="override" />`:null}
            ${N&&N!=="idle"&&N!=="none"?S`<rect x=${m(f)} y=${l+3} width=${a} height=${Ce} fill=${Ee[N]??Ee.idle} />`:null}
          </g>`})}
      <polyline points=${v} fill="none" stroke="var(--vse-sell-line)" stroke-width="1.5" />
      ${n.threshold!==null?S`<line x1=${j} x2=${s} y1=${c(n.threshold)} y2=${c(n.threshold)} class="threshold" />`:null}
      ${je}
      ${w!==null?S`<line x1=${w} x2=${w} y1="0" y2=${l+Ce+4} class="now" />`:null}
      ${bt.map(({i:g,label:f})=>S`<text x=${m(g)} y=${l+22} class="tick" text-anchor=${g===0?"start":"middle"}>${f}</text>`)}
    </svg>`}var ct={en:{"tab.overview":"Overview","tab.planning":"Planning","tab.settings":"Settings","tab.history":"History","tab.diagnostics":"Diagnostics",simulation:"Simulation \u2013 nothing is written to Victron",loading:"Loading\u2026",not_loaded:"Victron Smart ESS is not loaded.","action.charge":"Charging","action.sell":"Selling","action.idle":"Normal ESS","action.none":"Not controlling","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Manual","controller.dess":"Victron DESS","mode.auto":"Automatic","mode.normal_ess":"Normal ESS","mode.force_charge":"Force charge","mode.force_sell":"Force sell","mode.off":"Off","label.mode":"Mode","label.reason":"Reason","label.controller":"In control","label.soc":"State of charge","label.capacity":"Capacity","label.available":"Available","label.battery_power":"Battery power","label.grid_power":"Grid","label.pv_power":"Solar","label.ev_power":"EV charger","label.buy":"Buy price","label.sell":"Sell price","label.next_charge":"Next charge","label.next_sell":"Next sell","label.margin":"Expected margin today","label.setpoint":"Target setpoint","label.safety":"Safety","label.communication":"Communication","label.limits":"Active limits","label.individual":"Batteries","label.forecast":"SoC forecast (estimate, ignores load and PV)","label.avg_buy":"Avg buy","label.avg_sell":"Avg sell","label.min":"Cheapest","label.max":"Most expensive","label.charge_time":"Charge time","label.sell_time":"Sell time","label.threshold":"Absolute charge price","label.now":"Now","label.planned":"Planned","label.executed":"Executed","label.power":"Expected setpoint","label.why":"Why","label.blocked_by":"Not done because","label.override":"Manual override","label.today":"Today","label.tomorrow":"Tomorrow","label.both":"Today + tomorrow",tomorrow_unavailable:"Prices for tomorrow are not available yet.",no_prices:"No price data available.","legend.charge":"Charge","legend.sell":"Sell","legend.idle":"Normal ESS","legend.blocked":"Blocked","legend.rejected":"Rejected (financial)","legend.sell_price":"Sell price","control.market_trading":"Market trading","control.auto_charge":"Automatic charging","control.auto_sell":"Automatic selling","control.simulation":"Simulation",ok:"OK","status.ok":"OK","status.warning":"Warning","status.trading_blocked":"Trading blocked","status.blocked":"Control blocked","comm.ok":"OK","comm.problem":"Problem","section.now":"Now","section.prices":"Prices and plan","section.system":"System","section.control":"Control","label.of":"of","label.ess_mode":"ESS mode","label.prev_quarter":"Previous quarter","label.next_quarter":"Next quarter","limit.import":"Max. grid import","limit.export":"Max. grid export","limit.bms":"BMS charge limit","limit.feed_in":"GX feed-in limit","limit.unlimited":"Unlimited","limit.none":"No limits reported","label.margin_plan":"Expected margin","label.margin_kwh":"Margin per kWh","section.day_prices":"Prices","section.day_plan":"Plan","note.netting":"Netting (salderingsregeling) is active until {date}. Until then the sell price equals the buy price, so the red sell line lies on top of the bars. From {date}: {model}.","note.sell_model":"Sell price: {model}.","nocharge.above_fixed_price":"No charging planned: this strategy only charges at or below {limit}, and the cheapest quarter is {value}. Choose another strategy to charge in the cheapest quarters.","nocharge.margin_below_minimum":"No charging planned: after battery losses the best margin is {value} per kWh, and your minimum is {limit}.","nocharge.auto_charge_disabled":"No charging planned: automatic charging is off.","nocharge.charge_quarters_zero":"No charging planned: the number of charge quarters is set to 0.","nocharge.charge_blocked":"No charging planned: the suitable quarters are blocked.","nocharge.no_charge_candidates":"No charging planned: the cheapest quarters in the planning horizon are on another day.","nocharge.no_useful_charge":"No charging planned: no charge quarter pays off enough later.","hist.import":"Import","hist.export":"Export","hist.charged":"Charged","hist.discharged":"Discharged","hist.cost":"Cost","hist.revenue":"Revenue","hist.cycles":"Cycles","hist.period":"Period","diag.card":"Card","diag.action":"Action","diag.provider":"Price source","diag.price_entity":"Price sensor","diag.quarters":"Quarters with prices","diag.buy_basis":"Buy price basis","diag.sell_basis":"Sell price basis","diag.age":"Age","method.temporary":"Temporary (RAM)","method.permanent":"Permanent (flash)","basis.provider_all_in":"Provider price (all-in)","basis.netting":"Netting (same as buy price)","basis.formula_fallback":"Formula (no provider feed-in price)","basis.missing":"Missing","basis.missing_market":"Missing market price","override.auto":"Auto","override.charge":"Charge","override.sell":"Sell","override.idle":"Normal","override.block":"Block",admin_only:"Only administrators can change settings.",saved:"Saved",reset:"Restore defaults",clear_overrides:"Clear manual overrides","group.strategy":"Trading strategy","group.battery":"Battery","group.power":"Power","group.prices":"Energy prices","group.advanced":"Advanced","group.notifications":"Notifications","history.measured":"Measured","history.calculated":"Calculated (meter \xD7 price of that quarter)","history.empty":"No history recorded yet. Configure the grid import/export meters and battery power sensor to collect data.","history.note":"Grid import/export are totals for the whole site and are not attributed to the battery. Trading profit and self-consumption savings are not yet calculated (in development).","period.day":"Day","period.week":"Week","period.month":"Month","period.year":"Year","field.grid_import_kwh":"Grid import (kWh)","field.grid_export_kwh":"Grid export (kWh)","field.import_cost_eur":"Import cost (\u20AC)","field.export_revenue_eur":"Export revenue (\u20AC)","field.battery_charged_kwh":"Battery charged (kWh)","field.battery_discharged_kwh":"Battery discharged (kWh)","field.charge_minutes":"Active charging (min)","field.sell_minutes":"Active selling (min)","field.cycles":"Equivalent full cycles","diag.entities":"Selected entities","diag.actuator":"Victron control","diag.issues":"Safety conditions","diag.decision":"Last decision","diag.prices":"Price data","diag.copy":"Copy diagnostics","diag.copied":"Copied to clipboard","diag.download_hint":"Full export: Settings \u2192 Devices & services \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Download diagnostics (sensitive data removed).","diag.version":"Version","diag.method":"Control method","diag.desired":"Desired setpoint","diag.written":"Last written","diag.readback":"Reported back","diag.failures":"Write failures","diag.mismatches":"Feedback mismatches","diag.last_error":"Last error","diag.dess":"DESS state","diag.none":"None","editor.entry":"Installation","editor.view":"View","editor.title":"Title","view.full":"All tabs"},nl:{"tab.overview":"Overzicht","tab.planning":"Planning","tab.settings":"Instellingen","tab.history":"Historie","tab.diagnostics":"Diagnostiek",simulation:"Simulatie \u2013 er wordt niets naar Victron geschreven",loading:"Laden\u2026",not_loaded:"Victron Smart ESS is niet geladen.","action.charge":"Laden","action.sell":"Verkopen","action.idle":"Normaal ESS","action.none":"Geen aansturing","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Handmatig","controller.dess":"Victron DESS","mode.auto":"Automatisch","mode.normal_ess":"Normaal ESS","mode.force_charge":"Geforceerd laden","mode.force_sell":"Geforceerd verkopen","mode.off":"Uit","label.mode":"Modus","label.reason":"Reden","label.controller":"Regie bij","label.soc":"Laadtoestand","label.capacity":"Capaciteit","label.available":"Beschikbaar","label.battery_power":"Accuvermogen","label.grid_power":"Net","label.pv_power":"Zon","label.ev_power":"Laadpaal","label.buy":"Inkoopprijs","label.sell":"Terugleverprijs","label.next_charge":"Volgende laadactie","label.next_sell":"Volgende verkoop","label.margin":"Verwachte marge vandaag","label.setpoint":"Gewenst setpoint","label.safety":"Veiligheid","label.communication":"Communicatie","label.limits":"Actieve begrenzingen","label.individual":"Accu's","label.forecast":"SoC-voorspelling (schatting, zonder verbruik en zon)","label.avg_buy":"Gem. inkoop","label.avg_sell":"Gem. verkoop","label.min":"Goedkoopst","label.max":"Duurst","label.charge_time":"Laadduur","label.sell_time":"Verkoopduur","label.threshold":"Absolute laadprijs","label.now":"Nu","label.planned":"Gepland","label.executed":"Uitgevoerd","label.power":"Verwacht setpoint","label.why":"Waarom","label.blocked_by":"Niet uitgevoerd omdat","label.override":"Handmatig aanpassen","label.today":"Vandaag","label.tomorrow":"Morgen","label.both":"Vandaag + morgen",tomorrow_unavailable:"Prijzen voor morgen zijn nog niet beschikbaar.",no_prices:"Geen prijsgegevens beschikbaar.","legend.charge":"Laden","legend.sell":"Verkopen","legend.idle":"Normaal ESS","legend.blocked":"Geblokkeerd","legend.rejected":"Afgewezen (financieel)","legend.sell_price":"Verkoopprijs","control.market_trading":"Markthandel","control.auto_charge":"Automatisch laden","control.auto_sell":"Automatisch verkopen","control.simulation":"Simulatie",ok:"OK","status.ok":"In orde","status.warning":"Waarschuwing","status.trading_blocked":"Handel geblokkeerd","status.blocked":"Aansturing geblokkeerd","comm.ok":"In orde","comm.problem":"Probleem","section.now":"Nu","section.prices":"Prijzen en planning","section.system":"Systeem","section.control":"Bediening","label.of":"van","label.ess_mode":"ESS-modus","label.prev_quarter":"Vorig kwartier","label.next_quarter":"Volgend kwartier","limit.import":"Max. netafname","limit.export":"Max. teruglevering","limit.bms":"BMS-laadlimiet","limit.feed_in":"GX-terugleverlimiet","limit.unlimited":"Onbeperkt","limit.none":"Geen limieten gemeld","label.margin_plan":"Verwachte marge","label.margin_kwh":"Marge per kWh","section.day_prices":"Prijzen","section.day_plan":"Plan","note.netting":"De salderingsregeling is actief tot {date}. Tot dan is de terugleverprijs gelijk aan de inkoopprijs, daarom valt de rode terugleverlijn over de staven. Vanaf {date}: {model}.","note.sell_model":"Terugleverprijs: {model}.","nocharge.above_fixed_price":"Geen laden gepland: deze strategie laadt alleen op of onder {limit}, en het goedkoopste kwartier is {value}. Kies een andere strategie om in de goedkoopste kwartieren te laden.","nocharge.margin_below_minimum":"Geen laden gepland: na accuverlies is de beste marge {value} per kWh, en jouw minimum is {limit}.","nocharge.auto_charge_disabled":"Geen laden gepland: automatisch laden staat uit.","nocharge.charge_quarters_zero":"Geen laden gepland: het aantal laadkwartieren staat op 0.","nocharge.charge_blocked":"Geen laden gepland: de geschikte kwartieren zijn geblokkeerd.","nocharge.no_charge_candidates":"Geen laden gepland: de goedkoopste kwartieren binnen de planningshorizon vallen op een andere dag.","nocharge.no_useful_charge":"Geen laden gepland: geen enkel laadkwartier levert later genoeg op.","hist.import":"Afname","hist.export":"Teruglevering","hist.charged":"Geladen","hist.discharged":"Ontladen","hist.cost":"Kosten","hist.revenue":"Opbrengst","hist.cycles":"Cycli","hist.period":"Periode","diag.card":"Kaart","diag.action":"Actie","diag.provider":"Prijsbron","diag.price_entity":"Prijssensor","diag.quarters":"Kwartieren met prijzen","diag.buy_basis":"Basis inkoopprijs","diag.sell_basis":"Basis terugleverprijs","diag.age":"Leeftijd","method.temporary":"Tijdelijk (RAM)","method.permanent":"Permanent (flash)","basis.provider_all_in":"Prijs van provider (all-in)","basis.netting":"Saldering (gelijk aan inkoopprijs)","basis.formula_fallback":"Formule (geen terugleverprijs van provider)","basis.missing":"Ontbreekt","basis.missing_market":"Marktprijs ontbreekt","override.auto":"Auto","override.charge":"Laden","override.sell":"Verkopen","override.idle":"Normaal","override.block":"Blokkeren",admin_only:"Alleen beheerders kunnen instellingen wijzigen.",saved:"Opgeslagen",reset:"Standaardwaarden herstellen",clear_overrides:"Handmatige aanpassingen wissen","group.strategy":"Handelsstrategie","group.battery":"Accu","group.power":"Vermogen","group.prices":"Energieprijzen","group.advanced":"Geavanceerd","group.notifications":"Notificaties","history.measured":"Gemeten","history.calculated":"Berekend (meter \xD7 prijs van dat kwartier)","history.empty":"Nog geen historie vastgelegd. Configureer de netimport-/exportmeters en de accuvermogensensor om gegevens te verzamelen.","history.note":"Netimport/-export zijn totalen voor de hele aansluiting en worden niet aan de accu toegerekend. Handelswinst en besparing door eigen verbruik worden nog niet berekend (in ontwikkeling).","period.day":"Dag","period.week":"Week","period.month":"Maand","period.year":"Jaar","field.grid_import_kwh":"Netimport (kWh)","field.grid_export_kwh":"Netexport (kWh)","field.import_cost_eur":"Inkoopkosten (\u20AC)","field.export_revenue_eur":"Terugleveropbrengst (\u20AC)","field.battery_charged_kwh":"Accu geladen (kWh)","field.battery_discharged_kwh":"Accu ontladen (kWh)","field.charge_minutes":"Actief laden (min)","field.sell_minutes":"Actief verkopen (min)","field.cycles":"Equivalente volledige cycli","diag.entities":"Geselecteerde entiteiten","diag.actuator":"Victron-aansturing","diag.issues":"Veiligheidsvoorwaarden","diag.decision":"Laatste beslissing","diag.prices":"Prijsgegevens","diag.copy":"Diagnostiek kopi\xEBren","diag.copied":"Gekopieerd naar klembord","diag.download_hint":"Volledige export: Instellingen \u2192 Apparaten & diensten \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Diagnostiek downloaden (gevoelige gegevens verwijderd).","diag.version":"Versie","diag.method":"Aansturingsmethode","diag.desired":"Gewenst setpoint","diag.written":"Laatst geschreven","diag.readback":"Teruggemeld","diag.failures":"Schrijffouten","diag.mismatches":"Afwijkende terugmeldingen","diag.last_error":"Laatste fout","diag.dess":"DESS-status","diag.none":"Geen","editor.entry":"Installatie","editor.view":"Weergave","editor.title":"Titel","view.full":"Alle tabbladen"}},dt={en:{cheapest_quarter:"one of the cheapest quarters",most_expensive_quarter:"one of the most expensive quarters",trade_margin_ok:"trading margin above minimum",self_use_value_ok:"cheaper than expected future buy price",absolute_cheap_price:"price at or below absolute charge price",manual_override:"manual override",manual_block:"manually blocked",blocked_window:"blocked time window",margin_too_low:"margin too low",no_future_value:"no future sell or self-use value",better_for_self_use:"worth more for own use later",strategy_no_sell:"strategy does not sell",auto_sell_disabled:"automatic selling off",auto_charge_disabled:"automatic charging off",mode_off:"integration switched off",mode_normal_ess:"normal ESS mode",force_charge:"forced charge",force_sell:"forced sell",force_expired:"forced action ended",market_trading_off:"market trading off",trading_blocked:"trading blocked by safety",safety_block:"control blocked by safety",dess_active:"Victron Dynamic ESS active",no_plan_for_now:"no price for the current quarter",no_action_planned:"no action planned",above_restart_soc:"SoC above restart threshold",max_soc_reached:"maximum SoC reached",min_sell_soc_reached:"minimum sell SoC reached",below_restart_sell_soc:"SoC below sell restart threshold",soc_unknown:"SoC unknown",soc_invalid:"SoC invalid",soc_stale:"SoC outdated",individual_soc_unavailable:"individual battery SoC unavailable",price_unavailable:"current price unavailable",dess_state_unknown:"DESS state unknown",limits_not_confirmed:"installation limits not confirmed",setpoint_entity_unavailable:"setpoint entity unavailable",write_failures:"setpoint writes failing",readback_mismatch:"setpoint feedback differs",setpoint_not_restored:"normal setpoint not restored yet, the last charge or sell action may continue",battery_temp_unavailable:"battery temperature unavailable",battery_temp_out_of_range:"battery temperature out of range",grid_power_unavailable:"grid power unavailable",planned_charge:"planned charge",planned_sell:"planned sell",tomorrow_prices_unavailable:"tomorrow's prices not yet available",manual_strategy:"manual strategy: only manual quarters are executed"},nl:{cheapest_quarter:"een van de goedkoopste kwartieren",most_expensive_quarter:"een van de duurste kwartieren",trade_margin_ok:"handelsmarge boven minimum",self_use_value_ok:"goedkoper dan verwachte toekomstige inkoopprijs",absolute_cheap_price:"prijs op of onder absolute laadprijs",manual_override:"handmatig ingesteld",manual_block:"handmatig geblokkeerd",blocked_window:"geblokkeerd tijdvak",margin_too_low:"marge te laag",no_future_value:"geen toekomstige verkoop- of eigen-gebruikwaarde",better_for_self_use:"later meer waard voor eigen verbruik",strategy_no_sell:"strategie verkoopt niet",auto_sell_disabled:"automatisch verkopen uit",auto_charge_disabled:"automatisch laden uit",mode_off:"integratie uitgeschakeld",mode_normal_ess:"normale ESS-modus",force_charge:"geforceerd laden",force_sell:"geforceerd verkopen",force_expired:"geforceerde actie be\xEBindigd",market_trading_off:"markthandel uit",trading_blocked:"handel geblokkeerd door veiligheid",safety_block:"aansturing geblokkeerd door veiligheid",dess_active:"Victron Dynamic ESS actief",no_plan_for_now:"geen prijs voor het huidige kwartier",no_action_planned:"geen actie gepland",above_restart_soc:"SoC boven herstartgrens",max_soc_reached:"maximale SoC bereikt",min_sell_soc_reached:"minimale verkoop-SoC bereikt",below_restart_sell_soc:"SoC onder herstartgrens verkopen",soc_unknown:"SoC onbekend",soc_invalid:"SoC ongeldig",soc_stale:"SoC verouderd",individual_soc_unavailable:"individuele accu-SoC niet beschikbaar",price_unavailable:"actuele prijs niet beschikbaar",dess_state_unknown:"DESS-status onbekend",limits_not_confirmed:"installatielimieten niet bevestigd",setpoint_entity_unavailable:"setpoint-entiteit niet beschikbaar",write_failures:"schrijven setpoint mislukt",readback_mismatch:"terugmelding setpoint wijkt af",setpoint_not_restored:"normaal setpoint nog niet teruggezet, de laatste laad- of verkoopactie kan doorlopen",battery_temp_unavailable:"accutemperatuur niet beschikbaar",battery_temp_out_of_range:"accutemperatuur buiten bereik",grid_power_unavailable:"netvermogen niet beschikbaar",planned_charge:"geplande laadactie",planned_sell:"geplande verkoop",tomorrow_prices_unavailable:"prijzen voor morgen nog niet beschikbaar",manual_strategy:"handmatige strategie: alleen handmatige kwartieren worden uitgevoerd"}};function oe(n){return n&&n.toLowerCase().startsWith("nl")?"nl":"en"}function L(n,t){return ct[n][t]??ct.en[t]??t}function C(n,t){let[e]=t.split(":");return dt[n][e]??dt.en[e]??t}var Vt=["full","overview","planning","settings","history","diagnostics"],Y=class extends A{constructor(){super(...arguments);this._entries=[]}setConfig(e){this._config=e}connectedCallback(){super.connectedCallback(),this._load()}async _load(){if(this.hass)try{this._entries=await this.hass.callWS({type:"victron_smart_ess/entries"})}catch{this._entries=[]}}updated(e){e.has("hass")&&!this._entries.length&&this._load()}_set(e,r){if(!this._config)return;let i={...this._config,[e]:r||void 0};this._config=i,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:i},bubbles:!0,composed:!0}))}render(){let e=oe(this.hass?.locale?.language??this.hass?.language),r=this._config??{type:"custom:victron-smart-ess-card"};return d`
      <label>${L(e,"editor.entry")}
        <select @change=${i=>this._set("entry_id",i.target.value)}>
          <option value="" ?selected=${!r.entry_id}>—</option>
          ${this._entries.map(i=>d`<option value=${i.entry_id} ?selected=${r.entry_id===i.entry_id}>${i.title}</option>`)}
        </select>
      </label>
      <label>${L(e,"editor.view")}
        <select @change=${i=>this._set("view",i.target.value)}>
          ${Vt.map(i=>d`<option value=${i} ?selected=${(r.view??"full")===i}>${i==="full"?L(e,"view.full"):L(e,`tab.${i}`)}</option>`)}
        </select>
      </label>
      <label>${L(e,"editor.title")}
        <input type="text" .value=${r.title??""} @change=${i=>this._set("title",i.target.value)} />
      </label>
    `}};Y.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},Y.styles=F`
    :host { display: flex; flex-direction: column; gap: 12px; }
    label { display: flex; flex-direction: column; gap: 4px; font-size: 0.9em; }
    select, input { font: inherit; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  `;customElements.get("victron-smart-ess-card-editor")||customElements.define("victron-smart-ess-card-editor",Y);var b=(n,t,e,r,i,a={})=>({key:n,group:t,type:e,label:{en:r[0],nl:r[1]},help:{en:i[0],nl:i[1]},...a}),Te={max_self_consumption:{en:"Maximum self-consumption",nl:"Maximaal eigen verbruik"},balanced:{en:"Balanced",nl:"Gebalanceerd"},max_trading:{en:"Maximum market trading",nl:"Maximale markthandel"},cheap_charge_only:{en:"Charge below fixed price only",nl:"Alleen laden onder vaste prijs"},manual:{en:"Fully manual",nl:"Volledig handmatig"},calendar_day:{en:"Per calendar day",nl:"Per kalenderdag"},rolling:{en:"Rolling 24 hours",nl:"Voortschrijdend 24 uur"},provider:{en:"Provider price (all-in)",nl:"Prijs van provider (all-in)"},formula:{en:"Formula",nl:"Formule"},provider_return:{en:"Provider feed-in price",nl:"Terugleverprijs van provider"},same_as_buy:{en:"Same as buy price (netting)",nl:"Gelijk aan inkoopprijs (saldering)"},consumer_excl_tax:{en:"Consumer price excl. energy tax",nl:"Consumentenprijs excl. energiebelasting"},market:{en:"Bare market price",nl:"Kale marktprijs"}},pt={max_self_consumption:{en:"Charges in the cheapest quarters when that pays off later, and keeps the energy for your home. Never sells.",nl:"Laadt in de goedkoopste kwartieren als dat later genoeg oplevert, en bewaart de energie voor je huis. Verkoopt nooit."},balanced:{en:"Charges in the cheapest quarters and sells in the most expensive ones, but only when selling is worth more than using the energy yourself.",nl:"Laadt in de goedkoopste kwartieren en verkoopt in de duurste, maar alleen als verkopen meer oplevert dan zelf gebruiken."},max_trading:{en:"Sells as soon as the minimum margin is met, even when using the energy yourself is worth more.",nl:"Verkoopt zodra de minimale marge gehaald wordt, ook als zelf gebruiken meer waard is."},cheap_charge_only:{en:"Charges only at or below the absolute cheap charge price. Ignores the margin and the cheapest quarters of the day. Never sells.",nl:"Laadt alleen op of onder de absolute goedkope laadprijs. Kijkt niet naar de marge of de goedkoopste kwartieren van de dag. Verkoopt nooit."},manual:{en:"Does only what you set per quarter in Planning.",nl:"Doet alleen wat je zelf per kwartier instelt bij Planning."}},ht=[b("strategy","strategy","select",["Strategy","Strategie"],["How charging and selling are balanced against own consumption.","Hoe laden en verkopen worden afgewogen tegen eigen verbruik."],{options:["max_self_consumption","balanced","max_trading","cheap_charge_only","manual"]}),b("horizon","strategy","select",["Planning horizon","Planningshorizon"],["Quarter budgets per calendar day, or over the next 24 hours.","Kwartierbudgetten per kalenderdag, of over de komende 24 uur."],{options:["calendar_day","rolling"]}),b("charge_quarters","strategy","number",["Charge quarters","Laadkwartieren"],["Number of cheapest quarters selected for charging (max. charge duration).","Aantal goedkoopste kwartieren voor laden (max. laadduur)."],{min:0,max:96,step:1}),b("sell_quarters","strategy","number",["Sell quarters","Verkoopkwartieren"],["Number of most expensive quarters selected for selling (max. sell duration).","Aantal duurste kwartieren voor verkopen (max. verkoopduur)."],{min:0,max:96,step:1}),b("absolute_charge_price","strategy","number",["Absolute cheap charge price","Absolute goedkope laadprijs"],["At or below this buy price charging is allowed in any quarter (SoC limits still apply).","Op of onder deze inkoopprijs mag in ieder kwartier geladen worden (SoC-grenzen blijven gelden)."],{unit:"\u20AC/kWh",min:-1,max:1,step:.001}),b("min_margin","strategy","number",["Minimum margin","Minimale marge"],["Sell \u2212 buy / efficiency \u2212 wear must be at least this.","Verkoop \u2212 inkoop / rendement \u2212 slijtage moet minstens dit zijn."],{unit:"\u20AC/kWh",min:0,max:1,step:.001}),b("round_trip_efficiency","strategy","percent",["Round-trip efficiency","Round-trip-rendement"],["Energy out / energy in of the battery system.","Energie uit / energie in van het accusysteem."],{unit:"%",min:50,max:100,step:1}),b("battery_wear_cost","strategy","number",["Battery wear cost","Accuslijtagekosten"],["Cost per kWh cycled, deducted from every margin.","Kosten per gecyclede kWh, afgetrokken van iedere marge."],{unit:"\u20AC/kWh",min:0,max:.5,step:.001}),b("auto_charge","strategy","boolean",["Automatic charging","Automatisch laden"],["Allow planned and cheap-price charging.","Sta geplande en goedkope laadacties toe."]),b("auto_sell","strategy","boolean",["Automatic selling","Automatisch verkopen"],["Allow planned selling. Cheap charging keeps working when off.","Sta gepland verkopen toe. Goedkoop laden blijft werken als dit uit staat."]),b("max_charge_soc","battery","number",["Maximum charge SoC","Maximale laad-SoC"],["Automatic and forced charging stop here.","Automatisch en geforceerd laden stoppen hier."],{unit:"%",min:0,max:100,step:1}),b("restart_charge_soc","battery","number",["Restart charging below","Herstart laden onder"],["A new charge action only starts below this SoC.","Een nieuwe laadactie start alleen onder deze SoC."],{unit:"%",min:0,max:100,step:1}),b("min_sell_soc","battery","number",["Minimum sell SoC","Minimale verkoop-SoC"],["Selling stops here (energy reserve for own use).","Verkopen stopt hier (energiereserve voor eigen gebruik)."],{unit:"%",min:0,max:100,step:1}),b("restart_sell_soc","battery","number",["Restart selling from","Herstart verkopen vanaf"],["A new sell action only starts at or above this SoC.","Een nieuwe verkoopactie start pas vanaf deze SoC."],{unit:"%",min:0,max:100,step:1}),b("battery_min_temp_c","battery","number",["Minimum battery temperature","Minimale accutemperatuur"],["Trading is blocked below (needs temperature sensor).","Handel wordt eronder geblokkeerd (vereist temperatuursensor)."],{unit:"\xB0C",min:-30,max:30,step:1}),b("battery_max_temp_c","battery","number",["Maximum battery temperature","Maximale accutemperatuur"],["Trading is blocked above.","Handel wordt erboven geblokkeerd."],{unit:"\xB0C",min:20,max:80,step:1}),b("normal_setpoint_w","power","number",["Normal grid setpoint","Normaal gridsetpoint"],["Setpoint for normal ESS operation (negative = slight export).","Setpoint voor normaal ESS-bedrijf (negatief = lichte teruglevering)."],{unit:"W",min:-1e4,max:1e4,step:10}),b("charge_power_w","power","number",["Charge setpoint","Laadsetpoint"],["Grid import target while charging. Not the battery power.","Netimportdoel tijdens laden. Niet het accuvermogen."],{unit:"W",min:0,max:5e4,step:100}),b("sell_power_w","power","number",["Sell power","Verkoopvermogen"],["Grid export target while selling.","Netexportdoel tijdens verkopen."],{unit:"W",min:0,max:5e4,step:100}),b("force_max_minutes","power","number",["Max. forced action duration","Max. duur geforceerde actie"],["Forced charge/sell stops automatically after this time.","Geforceerd laden/verkopen stopt automatisch na deze tijd."],{unit:"min",min:5,max:1440,step:5}),b("tariff.buy_model","prices","select",["Buy price model","Inkoopprijsmodel"],["All-in price from the provider, or a formula from the market price.","All-in prijs van de provider, of een formule op de marktprijs."],{options:["provider","formula"]}),b("tariff.sell_model","prices","select",["Sell price model","Terugleverprijsmodel"],["Used when netting is not active. Zonneplan: 'provider feed-in price' uses the integration's return_price.","Gebruikt als saldering niet actief is. Zonneplan: 'terugleverprijs van provider' gebruikt de return_price van de integratie."],{options:["provider_return","consumer_excl_tax","same_as_buy","formula","market"]}),b("tariff.netting_enabled","prices","boolean",["Netting (salderingsregeling)","Salderingsregeling"],["While active the sell price equals the buy price.","Zolang actief is de terugleverprijs gelijk aan de inkoopprijs."]),b("tariff.netting_end","prices","text",["Netting ends on","Saldering eindigt op"],["First day without netting (NL: 2027-01-01).","Eerste dag zonder saldering (NL: 2027-01-01)."]),b("tariff.vat_rate","prices","percent",["VAT","Btw"],["VAT rate used in formulas.","Btw-tarief in formules."],{unit:"%",min:0,max:50,step:1}),b("tariff.energy_tax","prices","number",["Energy tax (excl. VAT)","Energiebelasting (excl. btw)"],["Used by the buy formula only. Enter the current rate yourself.","Alleen voor de inkoopformule. Vul zelf het actuele tarief in."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),b("tariff.buy_markup","prices","number",["Supplier markup buy (excl. VAT)","Leveranciersopslag inkoop (excl. btw)"],["Added to the market price in the buy formula.","Opgeteld bij de marktprijs in de inkoopformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),b("tariff.sell_markup","prices","number",["Markup sell (excl. VAT)","Opslag teruglevering (excl. btw)"],["Added to the market price in the sell formula.","Opgeteld bij de marktprijs in de terugleverformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),b("tariff.sell_vat","prices","boolean",["VAT on feed-in","Btw over teruglevering"],["Apply VAT in the sell formula.","Btw toepassen in de terugleverformule."]),b("tariff.sell_bonus_factor","prices","number",["Feed-in bonus factor","Terugleverbonusfactor"],["Multiplier for positive feed-in prices (e.g. 1.1).","Vermenigvuldiger voor positieve terugleverprijzen (bijv. 1,1)."],{min:.5,max:2,step:.01}),b("tariff.sell_fee","prices","number",["Feed-in costs","Terugleverkosten"],["Deducted from every sell price.","Afgetrokken van iedere terugleverprijs."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),b("tariff.battery_tax_correction","prices","number",["Battery tax correction","Belastingcorrectie thuisbatterij"],["Reserved for future storage tax rules; deducted from sell prices.","Gereserveerd voor toekomstige belastingregels; afgetrokken van terugleverprijzen."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),b("dess_check","advanced","boolean",["DESS conflict check","DESS-conflictcontrole"],["Never control while Victron Dynamic ESS is active.","Nooit aansturen zolang Victron Dynamic ESS actief is."]),b("max_sensor_age_s","advanced","number",["Maximum sensor age","Maximale leeftijd sensorgegevens"],["Older SoC readings block control (watchdog).","Oudere SoC-metingen blokkeren de aansturing (watchdog)."],{unit:"s",min:30,max:3600,step:10}),b("refresh_interval_s","advanced","number",["RAM setpoint refresh","RAM-setpoint verversen"],["How often an active temporary setpoint is rewritten.","Hoe vaak een actief tijdelijk setpoint opnieuw geschreven wordt."],{unit:"s",min:5,max:120,step:1}),b("setpoint_deadband_w","advanced","number",["Setpoint deadband","Setpoint-dode zone"],["Smaller changes are not written (prevents oscillation).","Kleinere wijzigingen worden niet geschreven (voorkomt oscillatie)."],{unit:"W",min:0,max:1e3,step:10}),b("readback_tolerance_w","advanced","number",["Feedback tolerance","Tolerantie terugmelding"],["Allowed difference between written and reported setpoint.","Toegestaan verschil tussen geschreven en teruggemeld setpoint."],{unit:"W",min:10,max:2e3,step:10}),b("max_write_failures","advanced","number",["Failures before blocking","Fouten voor blokkade"],["Consecutive write/feedback failures that stop active control.","Opeenvolgende schrijf-/terugmeldfouten die actieve aansturing stoppen."],{min:1,max:20,step:1}),b("notify_target","notifications","text",["Notification target","Notificatiedoel"],["A notify entity (notify.xxx) or notify service name (e.g. mobile_app_phone).","Een notify-entiteit (notify.xxx) of notify-dienstnaam (bijv. mobile_app_telefoon)."])],ut=[{key:"charge_start",en:"Charging started",nl:"Laden gestart"},{key:"charge_stop",en:"Charging stopped",nl:"Laden gestopt"},{key:"sell_start",en:"Selling started",nl:"Verkopen gestart"},{key:"sell_stop",en:"Selling stopped",nl:"Verkopen gestopt"},{key:"negative_price",en:"Negative prices",nl:"Negatieve prijzen"},{key:"max_soc_reached",en:"Maximum SoC reached",nl:"Maximale SoC bereikt"},{key:"min_sell_soc_reached",en:"Minimum sell SoC reached",nl:"Minimale verkoop-SoC bereikt"},{key:"sensor_unavailable",en:"Sensors unavailable",nl:"Sensoren onbeschikbaar"},{key:"communication_error",en:"Communication errors",nl:"Communicatiestoringen"},{key:"action_blocked",en:"Blocked actions",nl:"Geblokkeerde acties"},{key:"safety_issue",en:"Safety issues",nl:"Veiligheidsproblemen"},{key:"recovered",en:"Recovery after a fault",nl:"Herstel na storing"}];function J(n,t){return t.split(".").reduce((e,r)=>e?e[r]:void 0,n)}function gt(n,t){let e=t;return(n.type==="number"||n.type==="percent")&&(e=Number(t),n.type==="percent"&&(e=e/100),n.step!==void 0&&Number.isInteger(n.step)&&n.type==="number"&&(e=Math.round(e))),n.key.startsWith("tariff.")?{tariff:{[n.key.slice(7)]:e}}:{[n.key]:e}}var le="2026.12.10";var It=["overview","planning","settings","history","diagnostics"],mt="victron_smart_ess",Q=class extends A{constructor(){super(...arguments);this._tab="overview";this._day="today";this._selected=null;this._error=null;this._message=null;this._period="day";this._width=0}static getConfigElement(){return document.createElement("victron-smart-ess-card-editor")}static getStubConfig(){return{type:"custom:victron-smart-ess-card",view:"full"}}setConfig(e){if(!e)throw new Error("Invalid configuration");this._config={view:"full",...e},this._config.view&&this._config.view!=="full"&&(this._tab=this._config.view),this._resubscribe()}getCardSize(){return this._config?.view==="overview"?5:8}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}get uiLang(){return oe(this.hass?.locale?.language??this.hass?.language)}get loc(){return Xe(this.hass?.locale,this.uiLang,this._data?.time_zone??"UTC")}tr(e){return L(this.uiLang,e)}connectedCallback(){super.connectedCallback(),this._resubscribe(),typeof ResizeObserver<"u"&&(this._resize??=new ResizeObserver(e=>{let r=Math.round(e[0]?.contentRect.width??0);Math.abs(r-this._width)>=4&&(this._width=r)}),this._resize.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._unsubscribe(),this._resize?.disconnect()}_basis(e){if(!e)return"\u2013";let r=`basis.${e}`,i=this.tr(r);return i!==r?i:Te[e]?.[this.uiLang]??e}_sellNote(e){let r=!!J(e.settings,"tariff.netting_enabled"),i=String(J(e.settings,"tariff.netting_end")??""),a=this._basis(String(J(e.settings,"tariff.sell_model")??"")),s=e.plan?.days?.[0]?.date??"";return r&&i&&(!s||s<i)?this.tr("note.netting").replaceAll("{date}",st(i,this.loc)).replace("{model}",a):this.tr("note.sell_model").replace("{model}",this._basis(e.prices?.sell_basis??null))}updated(e){e.has("hass")&&this.hass&&!this._unsub&&this._resubscribe()}_unsubscribe(){this._unsub&&(this._unsub.then(e=>e()).catch(()=>{}),this._unsub=void 0)}_resubscribe(){!this.hass||!this._config||!this.isConnected||this._unsub&&this._subscribedEntry===(this._config.entry_id??"")||(this._unsubscribe(),this._subscribedEntry=this._config.entry_id??"",this._unsub=this.hass.connection.subscribeMessage(e=>{this._data=e,this._error=null},{type:`${mt}/subscribe`,entry_id:this._config.entry_id||null}),this._unsub.catch(e=>{this._error=e?.message??this.tr("not_loaded"),this._unsub=void 0}))}async _ws(e,r={}){if(!this.hass||!this._data)return!1;try{return await this.hass.callWS({type:`${mt}/${e}`,entry_id:this._data.entry_id,...r}),this._message=this.tr("saved"),setTimeout(()=>this._message=null,2500),!0}catch(i){let a=String(i?.message??i).split(",").map(s=>C(this.uiLang,s.trim())).join(", ");return this._message=`\u26A0 ${a}`,!1}}render(){let e=this._config?.view??"full",r=this._data,i=this._config?.title??r?.title??"Victron Smart ESS";return this._error&&!r?d`<ha-card><div class="pad muted">${this._error}</div></ha-card>`:r?d`
      <ha-card>
        <div class="header">
          <div class="title">${i}</div>
          ${r.settings.simulation?d`<span class="badge sim">${this.tr("simulation")}</span>`:u}
        </div>
        ${e==="full"?d`<div class="tabs" role="tablist">
              ${It.map(a=>d`<button role="tab" aria-selected=${this._tab===a} class=${this._tab===a?"active":""} @click=${()=>this._tab=a}>
                  ${this.tr(`tab.${a}`)}
                </button>`)}
            </div>`:u}
        <div class="body">${this._renderTab(r)}</div>
        ${this._message?d`<div class="toast">${this._message}</div>`:u}
      </ha-card>
    `:d`<ha-card><div class="pad muted">${this.tr("loading")}</div></ha-card>`}_renderTab(e){switch(this._tab){case"planning":return this._renderPlanning(e);case"settings":return this._renderSettings(e);case"history":return this._renderHistory(e);case"diagnostics":return this._renderDiagnostics(e);default:return this._renderOverview(e)}}_metric(e,r,i=""){return d`<div class="metric ${i}"><span class="label">${e}</span><span class="value">${r}</span></div>`}_entityText(e,r){let i=e.entities?.find(s=>s.role===r&&s.available);if(!i?.state)return null;let a=this.hass?.states?.[i.entity_id];return a&&this.hass?.formatEntityState?.(a)||i.state}_renderOverview(e){let r=e.readings??{},i=e.decision,a=this.uiLang,s=r.soc,l=e.settings,o=!(e.safety?.issues??[]).some(_=>["setpoint_entity_unavailable","write_failures","readback_mismatch","setpoint_not_restored","soc_stale"].includes(_.code)),c=Ye(e,this.loc,_=>this.tr(_)),p=this._entityText(e,"ess_mode");p&&c.unshift([this.tr("label.ess_mode"),p]);let h=e.plan?.days?.[0]?.expected_margin_eur,m=!!this.hass?.user?.is_admin,v=e.safety?.status??"ok",w=d`<span class="muted">–</span>`;return d`
      <div class="status ${i?.action??"idle"}">
        <div class="status-main">
          <span class="dot"></span>
          <span class="status-action">${this.tr(`action.${i?.action??"none"}`)}</span>
          <span class="muted">· ${this.tr(`mode.${l.control_mode}`)}</span>
        </div>
        <div class="status-reason">${i?C(a,i.reason):"\u2013"}</div>
        <div class="status-sub muted">
          ${this.tr("label.controller")}: ${this.tr(`controller.${i?.controller??"victron_ess"}`)} ·
          ${this.tr("label.setpoint")}: ${y(i?.setpoint_w??null,this.loc)}
          ${i?.blocked?.length?d` · ⚠ ${i.blocked.map(_=>C(a,_)).join(", ")}`:u}
        </div>
      </div>

      <div class="soc">
        <div class="soc-head">
          <span>${this.tr("label.soc")} <b class="soc-pct">${P(s,0,"%",this.loc)}</b></span>
          <span class="muted">${P(r.available_kwh,1,"",this.loc)} ${this.tr("label.of")} ${P(r.capacity_kwh,1,"kWh",this.loc)}</span>
        </div>
        <div class="bar"><div class="fill" style="width:${s??0}%"></div>
          <div class="mark" style="left:${l.min_sell_soc}%" title="min sell"></div>
          <div class="mark" style="left:${l.restart_charge_soc}%" title="restart"></div>
          <div class="mark max" style="left:${l.max_charge_soc}%" title="max"></div>
        </div>
        ${(r.soc_individual??[]).length?d`<div class="individual">${this.tr("label.individual")}:
              ${r.soc_individual.map((_,R)=>d`<span class="chip">#${R+1} ${P(_,0,"%",this.loc)}</span>`)}</div>`:u}
      </div>

      <section>
        <h3>${this.tr("section.now")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.battery_power"),y(r.battery_power_w,this.loc))}
          ${this._metric(this.tr("label.grid_power"),y(r.grid_power_w,this.loc))}
          ${this._metric(this.tr("label.pv_power"),y(r.pv_power_w,this.loc))}
          ${r.ev_power_w!==null&&r.ev_power_w!==void 0?this._metric(this.tr("label.ev_power"),y(r.ev_power_w,this.loc)):u}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.prices")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.buy"),x(e.prices?.current_buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(e.prices?.current_sell,this.loc))}
          ${this._metric(this.tr("label.next_charge"),e.next_charge?ke(e.next_charge.start,this.loc):w,"charge")}
          ${this._metric(this.tr("label.next_sell"),e.next_sell?ke(e.next_sell.start,this.loc):w,"sell")}
        </div>
        <div class="row-line">
          <span class="muted">${this.tr("label.margin")}</span>
          <b>${se(h,this.loc)}</b>
        </div>
      </section>

      <section>
        <h3>${this.tr("section.system")}</h3>
        <div class="chips">
          <span class="state ${v==="ok"?"good":v==="warning"?"warn":"bad"}">
            ${this.tr("label.safety")}: ${this.tr(`status.${v}`)}</span>
          <span class="state ${o?"good":"bad"}">
            ${this.tr("label.communication")}: ${o?this.tr("comm.ok"):this.tr("comm.problem")}</span>
        </div>
        <div class="limits">
          ${c.length?c.map(([_,R])=>d`<div class="row-line"><span class="muted">${_}</span><span>${R}</span></div>`):d`<div class="muted small">${this.tr("limit.none")}</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.control")}</h3>
        <div class="modebar" role="radiogroup">
          ${["auto","normal_ess","force_charge","force_sell","off"].map(_=>d`<button role="radio" aria-checked=${l.control_mode===_} class=${l.control_mode===_?"active":""}
              @click=${()=>this._ws("set_mode",{mode:_})}>${this.tr(`mode.${_}`)}</button>`)}
        </div>
        <div class="switches">
          ${["market_trading","auto_charge","auto_sell","simulation"].map(_=>d`<label class="switch-row">
              <span>${this.tr(`control.${_}`)}</span>
              <input type="checkbox" class="switch" role="switch" .checked=${!!l[_]} ?disabled=${!m}
                @change=${R=>this._ws("update_settings",{changes:{[_]:R.target.checked}})} />
            </label>`)}
        </div>
      </section>
    `}_visibleSlots(e){let r=e.plan?.slots??[];if(this._day==="both"||!r.length)return r;let i=e.plan?.days?.[0]?.date;return r.filter(a=>et(a.start,e.time_zone)===i==(this._day==="today"))}_noChargeNote(e){return e?.no_charge_reason?this.tr(`nocharge.${e.no_charge_reason}`).replace("{value}",x(e.no_charge_value,this.loc)).replace("{limit}",x(e.no_charge_limit,this.loc)):null}_renderPlanning(e){let r=this.uiLang,i=e.plan;if(!i||!i.slots.length)return d`<div class="muted pad">${this.tr("no_prices")}</div>`;let a=this._visibleSlots(e),s=this._day==="tomorrow"?1:0,l=this._day==="both"?null:i.days[s],o=i.slots.find(h=>T(h.start)===this._selected)??null,c=this._sellNote(e),p=this._noChargeNote(l);return d`
      <div class="segmented">
        ${["today","tomorrow","both"].map(h=>d`<button class=${this._day===h?"active":""} @click=${()=>this._day=h}>${this.tr(`label.${h}`)}</button>`)}
      </div>
      ${i.tomorrow_available?u:d`<div class="note">${this.tr("tomorrow_unavailable")}</div>`}
      ${p?d`<div class="note">${p}</div>`:u}
      ${c?d`<div class="note info">${c}</div>`:u}
      ${a.length?d`<div class="chart-wrap">
            ${lt({slots:a,now:e.now,threshold:e.settings.absolute_charge_price??null,selected:this._selected,executed:e.executed??{},socForecast:i.soc_forecast,loc:this.loc,width:Math.max((this._width||400)-32,240),onSelect:h=>this._selected=T(h.start)})}
          </div>
          <div class="legend">
            ${["charge","sell","idle","blocked","rejected"].map(h=>d`<span><i class="sw ${h}"></i>${this.tr(`legend.${h}`)}</span>`)}
            <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
            <span><i class="ln thr"></i>${this.tr("label.threshold")}</span>
            ${i.soc_forecast?d`<span><i class="ln soc"></i>${this.tr("label.forecast")}</span>`:u}
            <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
          </div>`:d`<div class="muted pad">${this.tr("tomorrow_unavailable")}</div>`}
      ${o?this._renderSlotDetail(e,o,a):u}
      ${l?d`<section>
            <h3>${this.tr("section.day_prices")}</h3>
            <div class="grid flow">
              ${this._metric(this.tr("label.avg_buy"),x(l.avg_buy,this.loc))}
              ${this._metric(this.tr("label.avg_sell"),x(l.avg_sell,this.loc))}
              ${this._metric(this.tr("label.min"),x(l.min_buy,this.loc))}
              ${this._metric(this.tr("label.max"),x(l.max_sell,this.loc))}
            </div>
          </section>
          <section>
            <h3>${this.tr("section.day_plan")}</h3>
            <div class="grid flow">
              ${this._metric(this.tr("label.charge_time"),Se(l.charge_quarters,this.loc),"charge")}
              ${this._metric(this.tr("label.sell_time"),Se(l.sell_quarters,this.loc),"sell")}
              ${this._metric(this.tr("label.margin_plan"),se(l.expected_margin_eur,this.loc))}
            </div>
          </section>`:u}
      ${i.notes.filter(h=>h!=="tomorrow_prices_unavailable").map(h=>d`<div class="note">${C(r,h)}</div>`)}
    `}_renderSlotDetail(e,r,i){let a=this.uiLang,s=T(r.start),l=e.executed?.[s],o=i.findIndex(p=>T(p.start)===s),c=p=>{let h=i[o+p];h&&(this._selected=T(h.start))};return d`
      <div class="detail">
        <div class="detail-head">
          <button class="step" aria-label=${this.tr("label.prev_quarter")} ?disabled=${o<=0} @click=${()=>c(-1)}>‹</button>
          <b>${xe(r.start,this.loc)}–${xe(r.end,this.loc)}</b>
          <button class="step" aria-label=${this.tr("label.next_quarter")} ?disabled=${o<0||o>=i.length-1} @click=${()=>c(1)}>›</button>
          <span class="pill ${r.action}">${this.tr("label.planned")}: ${this.tr(`action.${r.action}`)}</span>
          ${l?d`<span class="pill ${l}">${this.tr("label.executed")}: ${this.tr(`action.${l}`)}</span>`:u}
        </div>
        <div class="grid">
          ${this._metric(this.tr("label.buy"),x(r.buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(r.sell,this.loc))}
          ${this._metric(this.tr("label.power"),y(r.power_w,this.loc))}
          ${this._metric(this.tr("label.margin_kwh"),r.margin===null?"\u2013":x(r.margin,this.loc))}
        </div>
        ${r.reasons.length?d`<div><span class="muted">${this.tr("label.why")}:</span> ${r.reasons.map(p=>C(a,p)).join(", ")}</div>`:u}
        ${r.rejected.length?d`<div class="warn"><span class="muted">${this.tr("label.blocked_by")}:</span> ${r.rejected.map(p=>C(a,p)).join(", ")}</div>`:u}
        ${!r.past&&this.hass?.user?.is_admin?d`<div class="override-row"><span class="muted">${this.tr("label.override")}:</span>
              ${["auto","charge","sell","idle","block"].map(p=>d`<button class=${(r.override??"auto")===p?"active":""} @click=${()=>this._ws("set_slot",{start:s,action:p})}>${this.tr(`override.${p}`)}</button>`)}</div>`:u}
      </div>
    `}_renderField(e,r){let i=this.uiLang,a=!!this.hass?.user?.is_admin,s=J(e.settings,r.key);r.type==="percent"&&typeof s=="number"&&(s=Math.round(s*1e3)/10);let l=p=>this._ws("update_settings",{changes:gt(r,p)}),o=r.type==="select"?pt[String(s)]:void 0,c;return r.type==="boolean"?c=d`<input type="checkbox" class="switch" role="switch" .checked=${!!s} ?disabled=${!a} @change=${p=>l(p.target.checked)} />`:r.type==="select"?c=d`<select ?disabled=${!a} @change=${p=>l(p.target.value)}>
        ${(r.options??[]).map(p=>d`<option value=${p} ?selected=${p===s}>${Te[p]?.[i]??p}</option>`)}
      </select>`:r.type==="text"?c=d`<input type="text" .value=${s??""} ?disabled=${!a} @change=${p=>l(p.target.value)} />`:c=d`<span class="num"><input type="number" .value=${String(s??"")} min=${r.min??""} max=${r.max??""} step=${r.step??"any"} ?disabled=${!a}
          @change=${p=>l(p.target.value)} />${r.unit?d`<span class="unit">${r.unit}</span>`:u}</span>`,d`<div class="field"><div class="flabel">${r.label[i]}</div><div class="finput">${c}</div><div class="fhelp">${r.help[i]}${o?d`<div class="fhelp-option">${o[i]}</div>`:u}</div></div>`}_renderSettings(e){let r=this.uiLang,i=!!this.hass?.user?.is_admin,a=["strategy","battery","power","prices","advanced","notifications"],s=e.settings.charge_power_tiers??[],l=e.settings.blocked_windows??[];return d`
      ${i?u:d`<div class="note">${this.tr("admin_only")}</div>`}
      ${a.map(o=>d`<details class="group" ?open=${o==="strategy"}>
          <summary>${this.tr(`group.${o}`)}</summary>
          ${ht.filter(c=>c.group===o).map(c=>this._renderField(e,c))}
          ${o==="power"?this._renderTiers(s,i):u}
          ${o==="strategy"?this._renderWindows(l,i):u}
          ${o==="notifications"?ut.map(c=>d`<label class="switch-row"><span>${c[r]}</span><input type="checkbox" class="switch" role="switch" .checked=${!!e.settings.notify_events?.[c.key]} ?disabled=${!i}
                  @change=${p=>this._ws("update_settings",{changes:{notify_events:{...e.settings.notify_events,[c.key]:p.target.checked}}})} /></label>`):u}
        </details>`)}
      ${i?d`<div class="actions">
            <button @click=${()=>this._ws("reset_settings")}>${this.tr("reset")}</button>
            <button @click=${()=>this._ws("clear_overrides")}>${this.tr("clear_overrides")}</button>
          </div>`:u}
    `}_renderTiers(e,r){let i=this.uiLang,a=s=>this._ws("update_settings",{changes:{charge_power_tiers:s}});return d`<div class="field col">
      <div class="flabel">${i==="nl"?"Laadsetpoint bij lage/negatieve prijzen":"Charge setpoint at low/negative prices"}</div>
      <div class="fhelp">${i==="nl"?"Bij een prijs op of onder de grens wordt dit setpoint gebruikt (begrensd door installatielimieten).":"At or below the price, this setpoint is used (clamped to installation limits)."}</div>
      ${e.map((s,l)=>d`<div class="tier">
          ≤ <input type="number" step="0.01" .value=${String(s.max_price)} ?disabled=${!r}
            @change=${o=>a(e.map((c,p)=>p===l?{...c,max_price:Number(o.target.value)}:c))} /> €/kWh →
          <input type="number" step="100" .value=${String(s.power_w)} ?disabled=${!r}
            @change=${o=>a(e.map((c,p)=>p===l?{...c,power_w:Math.round(Number(o.target.value))}:c))} /> W
          ${r?d`<button class="icon" @click=${()=>a(e.filter((o,c)=>c!==l))}>✕</button>`:u}
        </div>`)}
      ${r?d`<button class="small" @click=${()=>a([...e,{max_price:-.2,power_w:e[e.length-1]?.power_w??8e3}])}>+</button>`:u}
    </div>`}_renderWindows(e,r){let i=this.uiLang,a=l=>this._ws("update_settings",{changes:{blocked_windows:l}}),s=(l,o,c)=>a(e.map((p,h)=>h===l?{...p,[o]:c}:p));return d`<div class="field col">
      <div class="flabel">${i==="nl"?"Geblokkeerde tijdvakken (dagelijks)":"Blocked time windows (daily)"}</div>
      ${e.map((l,o)=>d`<div class="tier">
          <input type="time" .value=${l.start} ?disabled=${!r} @change=${c=>s(o,"start",c.target.value)} /> –
          <input type="time" .value=${l.end} ?disabled=${!r} @change=${c=>s(o,"end",c.target.value)} />
          <select ?disabled=${!r} @change=${c=>s(o,"action",c.target.value)}>
            ${["all","charge","sell"].map(c=>d`<option value=${c} ?selected=${l.action===c}>${c==="all"?i==="nl"?"alles":"all":this.tr(`legend.${c}`)}</option>`)}
          </select>
          ${r?d`<button class="icon" @click=${()=>a(e.filter((c,p)=>p!==o))}>✕</button>`:u}
        </div>`)}
      ${r?d`<button class="small" @click=${()=>a([...e,{start:"17:00",end:"20:00",action:"charge"}])}>+</button>`:u}
    </div>`}_renderHistory(e){let r=it(e.history?.days??{},this._period).slice(-14).reverse(),i=e.limits.battery_capacity_kwh||0,a=[{key:"grid_import_kwh",label:"hist.import",unit:"kWh",digits:1,kind:"measured"},{key:"grid_export_kwh",label:"hist.export",unit:"kWh",digits:1,kind:"measured"},{key:"battery_charged_kwh",label:"hist.charged",unit:"kWh",digits:1,kind:"measured"},{key:"battery_discharged_kwh",label:"hist.discharged",unit:"kWh",digits:1,kind:"measured"},{key:"import_cost_eur",label:"hist.cost",unit:"\u20AC",digits:2,kind:"calc"},{key:"export_revenue_eur",label:"hist.revenue",unit:"\u20AC",digits:2,kind:"calc"}],s=r[0],l=o=>i?P((o.battery_discharged_kwh??0)/i,2,"",this.loc):"\u2013";return d`
      <div class="segmented">
        ${["day","week","month","year"].map(o=>d`<button class=${this._period===o?"active":""} @click=${()=>this._period=o}>${this.tr(`period.${o}`)}</button>`)}
      </div>
      ${r.length?d`<section>
              <h3>${Ae(s.key,this._period,this.loc)}</h3>
              <div class="grid flow">
                ${a.map(o=>this._metric(`${this.tr(o.label)}`,o.unit==="\u20AC"?se(s.values[o.key]??0,this.loc):P(s.values[o.key]??0,o.digits,o.unit,this.loc),o.kind))}
                ${this._metric(this.tr("hist.cycles"),l(s.values),"calc")}
              </div>
            </section>
            <div class="table-wrap"><table class="history">
              <thead>
                <tr><th class="sticky">${this.tr("hist.period")}</th>
                  ${a.map(o=>d`<th class=${o.kind}>${this.tr(o.label)}<span class="unit">${o.unit}</span></th>`)}
                  <th class="calc">${this.tr("hist.cycles")}</th></tr>
              </thead>
              <tbody>
                ${r.map(o=>d`<tr><td class="sticky">${Ae(o.key,this._period,this.loc)}</td>
                    ${a.map(c=>d`<td>${P(o.values[c.key],c.digits,"",this.loc)}</td>`)}
                    <td>${l(o.values)}</td></tr>`)}
              </tbody></table></div>
            <div class="legend"><span><i class="sw measured"></i>${this.tr("history.measured")}</span><span><i class="sw calc"></i>${this.tr("history.calculated")}</span></div>`:d`<div class="muted pad">${this.tr("history.empty")}</div>`}
      <div class="note info">${this.tr("history.note")}</div>
    `}_row(e,r,i=""){return d`<div class="row-line ${i}"><span class="muted">${e}</span><span class="rv">${r}</span></div>`}_renderDiagnostics(e){let r=this.uiLang,i=e.actuator??{},a=e.decision,s=async()=>{await navigator.clipboard?.writeText(JSON.stringify(e,null,2)),this._message=this.tr("diag.copied")},l=e.safety?.issues??[],o=Number(i.write_failures??0),c=Number(i.readback_mismatches??0),p=i.last_error??e.last_error,h=m=>m.replaceAll("_"," ").replace(/^./,v=>v.toUpperCase());return d`
      <section>
        <h3>${this.tr("diag.actuator")}</h3>
        <div class="rows">
          ${this._row(this.tr("diag.version"),e.version===le?e.version:`${e.version} \xB7 ${this.tr("diag.card")} ${le}`)}
          ${this._row(this.tr("diag.method"),this.tr(`method.${e.control_method}`)===`method.${e.control_method}`?e.control_method:this.tr(`method.${e.control_method}`))}
          ${this._row(this.tr("diag.desired"),y(i.desired_w,this.loc))}
          ${this._row(this.tr("diag.written"),y(i.written_w,this.loc))}
          ${this._row(this.tr("diag.readback"),y(i.readback_w,this.loc))}
          ${this._row(this.tr("diag.failures"),String(o),o?"bad":"")}
          ${this._row(this.tr("diag.mismatches"),String(c),c?"bad":"")}
          ${this._row(this.tr("diag.dess"),e.readings?.dess_state??"\u2013")}
          ${this._row(this.tr("diag.last_error"),p??this.tr("diag.none"),p?"bad":"")}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.decision")}</h3>
        <div class="rows">
          ${a?d`${this._row(this.tr("diag.action"),this.tr(`action.${a.action}`))}
              ${this._row(this.tr("label.reason"),C(r,a.reason))}
              ${this._row(this.tr("label.controller"),this.tr(`controller.${a.controller}`))}
              ${this._row(this.tr("label.setpoint"),y(a.setpoint_w??null,this.loc))}`:d`<div class="muted">–</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.issues")}</h3>
        ${l.length?d`<div class="rows">${l.map(m=>d`<div class="row-line issue ${m.severity}"><span>${C(r,m.code)}${m.detail?d` <span class="muted">(${m.detail})</span>`:u}</span>
                <span class="state ${m.severity==="warning"?"warn":"bad"}">${m.severity==="warning"?this.tr("status.warning"):m.severity==="block_trading"?this.tr("status.trading_blocked"):this.tr("status.blocked")}</span></div>`)}</div>`:d`<div class="chips"><span class="state good">${this.tr("diag.none")}</span></div>`}
      </section>

      <section>
        <h3>${this.tr("diag.prices")}</h3>
        <div class="rows">
          ${this._row(this.tr("diag.provider"),e.provider??"\u2013")}
          ${this._row(this.tr("diag.price_entity"),d`<span class="mono">${e.prices?.entity_id??"\u2013"}</span>`,"stack")}
          ${this._row(this.tr("diag.quarters"),String(e.prices?.count??0))}
          ${this._row(this.tr("diag.buy_basis"),this._basis(e.prices?.buy_basis))}
          ${this._row(this.tr("diag.sell_basis"),this._basis(e.prices?.sell_basis))}
          ${(e.prices?.errors??[]).length?this._row("\u26A0",e.prices.errors.map(m=>C(r,m)).join(", "),"bad"):u}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.entities")}</h3>
        <div class="rows">
          ${e.entities.map(m=>d`<div class="entity ${m.available?"":"bad"}">
              <div class="ename"><span>${h(m.role)}</span><span class="mono muted">${m.entity_id}</span></div>
              <div class="evalue"><span>${m.state??"\u2013"}${m.available&&m.unit?` ${m.unit}`:""}</span><span class="muted small">${m.age_s===null?"\u2013":`${m.age_s} s`}</span></div>
            </div>`)}
        </div>
      </section>
      <div class="actions"><button @click=${s}>${this.tr("diag.copy")}</button></div>
      <div class="muted small">${this.tr("diag.download_hint")}</div>
    `}};Q.properties={hass:{attribute:!1},_config:{state:!0},_data:{state:!0},_tab:{state:!0},_day:{state:!0},_selected:{state:!0},_error:{state:!0},_message:{state:!0},_period:{state:!0},_width:{state:!0}},Q.styles=F`
    :host {
      display: block;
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
    .tabs { display: flex; gap: 2px; padding: 0 8px; border-bottom: 1px solid var(--divider-color); overflow-x: auto; scrollbar-width: none; }
    .tabs::-webkit-scrollbar { display: none; }
    .tabs button { flex: 1 0 auto; background: none; border: none; padding: 10px 6px 8px; color: var(--secondary-text-color); cursor: pointer; border-bottom: 2px solid transparent; font: inherit; white-space: nowrap; }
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
    .note.info { background: var(--secondary-background-color); color: var(--secondary-text-color); }
    .chart-wrap { width: 100%; overflow: hidden; }
    .chart { display: block; max-width: 100%; touch-action: pan-y; user-select: none; }
    .detail-head .step { min-width: 40px; min-height: 36px; font-size: 20px; line-height: 1; padding: 0 8px; }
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
    details.group { border: 1px solid var(--divider-color); border-radius: var(--vse-radius); padding: 0 12px; }
    details.group[open] { padding-bottom: 6px; }
    details.group summary { cursor: pointer; font-weight: 500; padding: 10px 0; list-style: none; display: flex; justify-content: space-between; align-items: center; }
    details.group summary::-webkit-details-marker { display: none; }
    details.group summary::after { content: "›"; font-size: 1.3em; line-height: 1; color: var(--secondary-text-color); transition: transform 0.2s; }
    details.group[open] summary::after { transform: rotate(90deg); }
    .field { display: grid; grid-template-columns: minmax(0, 1fr) auto; column-gap: 12px; row-gap: 2px; align-items: center; padding: 8px 0; border-top: 1px solid var(--divider-color); }
    .field .fhelp { grid-column: 1 / -1; }
    .finput { justify-self: end; max-width: 60vw; }
    .finput select { max-width: min(260px, 60vw); }
    .field.col { display: flex; flex-direction: column; align-items: stretch; gap: 6px; }
    .flabel { font-size: 0.95em; }
    .fhelp-option { margin-top: 4px; color: var(--primary-text-color); }
    .fhelp { font-size: 0.78em; color: var(--secondary-text-color); }
    .num { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
    .unit { font-size: 0.8em; color: var(--secondary-text-color); }
    input[type="number"], input[type="text"], input[type="time"], select { font: inherit; padding: 4px 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
    input[type="number"] { width: 90px; }
    .tier { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .table-wrap { overflow-x: auto; }
    table { border-collapse: collapse; width: 100%; font-size: 0.85em; }
    th, td { text-align: left; padding: 4px 6px; border-bottom: 1px solid var(--divider-color); }
    table.history th, table.history td { text-align: right; white-space: nowrap; }
    table.history th { font-weight: 500; vertical-align: bottom; }
    table.history th .unit { display: block; font-weight: 400; }
    table.history .sticky { text-align: left; position: sticky; left: 0; background: var(--ha-card-background, var(--card-background-color)); }
    .rows { display: flex; flex-direction: column; }
    .rows > * + * { border-top: 1px solid var(--divider-color); }
    .rv { text-align: right; min-width: 0; overflow-wrap: anywhere; }
    .row-line.stack { flex-direction: column; gap: 2px; }
    .row-line.stack .rv { text-align: left; font-size: 0.85em; }
    .row-line.bad .rv { color: var(--error-color, #c62828); }
    .entity { display: flex; justify-content: space-between; gap: 12px; padding: 6px 2px; font-size: 0.92em; }
    .ename, .evalue { display: flex; flex-direction: column; min-width: 0; }
    .ename .mono { font-size: 0.75em; overflow-wrap: anywhere; }
    .evalue { text-align: right; white-space: nowrap; }
    .entity.bad .evalue span:first-child, .entity.bad .ename span:first-child { color: var(--error-color, #c62828); }
    th.measured { border-top: 3px solid var(--vse-charge); } th.calc { border-top: 3px solid var(--vse-soc); }
    tr.bad td { color: var(--error-color, #c62828); }
    .mono { font-family: var(--code-font-family, monospace); font-size: 0.85em; word-break: break-all; }
    h4 { margin: 4px 0 0; font-weight: 500; }
    ul { margin: 0; padding-left: 18px; }
    li.block_all { color: var(--error-color, #c62828); } li.block_trading { color: var(--vse-sell); }
    .toast { position: sticky; bottom: 0; padding: 6px 16px; background: var(--secondary-background-color); font-size: 0.85em; }
    @media (max-width: 480px) { .body { padding: 10px; } .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .modebar button { font-size: 0.8em; padding: 8px 2px; } }
  `;customElements.get("victron-smart-ess-card")||customElements.define("victron-smart-ess-card",Q);window.customCards=window.customCards||[];window.customCards.some(n=>n.type==="victron-smart-ess-card")||window.customCards.push({type:"victron-smart-ess-card",name:"Victron Smart ESS",description:"Price-aware Victron ESS control: overview, planning, settings, history and diagnostics.",preview:!1,documentationURL:"https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/dashboard.md"});console.info(`%c VICTRON-SMART-ESS-CARD %c ${le} `,"background:#2e7d32;color:#fff","");export{Q as VictronSmartEssCard};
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
