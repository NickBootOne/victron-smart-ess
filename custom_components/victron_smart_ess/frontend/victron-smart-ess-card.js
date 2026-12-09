var te=globalThis,ie=te.ShadowRoot&&(te.ShadyCSS===void 0||te.ShadyCSS.nativeShadow)&&"adoptedStyleSheets"in Document.prototype&&"replace"in CSSStyleSheet.prototype,de=Symbol(),Me=new WeakMap,F=class{constructor(t,e,i){if(this._$cssResult$=!0,i!==de)throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");this.cssText=t,this.t=e}get styleSheet(){let t=this.o,e=this.t;if(ie&&t===void 0){let i=e!==void 0&&e.length===1;i&&(t=Me.get(e)),t===void 0&&((this.o=t=new CSSStyleSheet).replaceSync(this.cssText),i&&Me.set(e,t))}return t}toString(){return this.cssText}},Ne=s=>new F(typeof s=="string"?s:s+"",void 0,de),I=(s,...t)=>{let e=s.length===1?s[0]:t.reduce((i,r,n)=>i+(a=>{if(a._$cssResult$===!0)return a.cssText;if(typeof a=="number")return a;throw Error("Value passed to 'css' function must be a 'css' function result: "+a+". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.")})(r)+s[n+1],s[0]);return new F(e,s,de)},Le=(s,t)=>{if(ie)s.adoptedStyleSheets=t.map(e=>e instanceof CSSStyleSheet?e:e.styleSheet);else for(let e of t){let i=document.createElement("style"),r=te.litNonce;r!==void 0&&i.setAttribute("nonce",r),i.textContent=e.cssText,s.appendChild(i)}},pe=ie?s=>s:s=>s instanceof CSSStyleSheet?(t=>{let e="";for(let i of t.cssRules)e+=i.cssText;return Ne(e)})(s):s;var{is:mt,defineProperty:bt,getOwnPropertyDescriptor:vt,getOwnPropertyNames:_t,getOwnPropertySymbols:ft,getPrototypeOf:yt}=Object,re=globalThis,Pe=re.trustedTypes,wt=Pe?Pe.emptyScript:"",$t=re.reactiveElementPolyfillSupport,B=(s,t)=>s,ue={toAttribute(s,t){switch(t){case Boolean:s=s?wt:null;break;case Object:case Array:s=s==null?s:JSON.stringify(s)}return s},fromAttribute(s,t){let e=s;switch(t){case Boolean:e=s!==null;break;case Number:e=s===null?null:Number(s);break;case Object:case Array:try{e=JSON.parse(s)}catch{e=null}}return e}},De=(s,t)=>!mt(s,t),Re={attribute:!0,type:String,converter:ue,reflect:!1,useDefault:!1,hasChanged:De};Symbol.metadata??=Symbol("metadata"),re.litPropertyMetadata??=new WeakMap;var S=class extends HTMLElement{static addInitializer(t){this._$Ei(),(this.l??=[]).push(t)}static get observedAttributes(){return this.finalize(),this._$Eh&&[...this._$Eh.keys()]}static createProperty(t,e=Re){if(e.state&&(e.attribute=!1),this._$Ei(),this.prototype.hasOwnProperty(t)&&((e=Object.create(e)).wrapped=!0),this.elementProperties.set(t,e),!e.noAccessor){let i=Symbol(),r=this.getPropertyDescriptor(t,i,e);r!==void 0&&bt(this.prototype,t,r)}}static getPropertyDescriptor(t,e,i){let{get:r,set:n}=vt(this.prototype,t)??{get(){return this[e]},set(a){this[e]=a}};return{get:r,set(a){let l=r?.call(this);n?.call(this,a),this.requestUpdate(t,l,i)},configurable:!0,enumerable:!0}}static getPropertyOptions(t){return this.elementProperties.get(t)??Re}static _$Ei(){if(this.hasOwnProperty(B("elementProperties")))return;let t=yt(this);t.finalize(),t.l!==void 0&&(this.l=[...t.l]),this.elementProperties=new Map(t.elementProperties)}static finalize(){if(this.hasOwnProperty(B("finalized")))return;if(this.finalized=!0,this._$Ei(),this.hasOwnProperty(B("properties"))){let e=this.properties,i=[..._t(e),...ft(e)];for(let r of i)this.createProperty(r,e[r])}let t=this[Symbol.metadata];if(t!==null){let e=litPropertyMetadata.get(t);if(e!==void 0)for(let[i,r]of e)this.elementProperties.set(i,r)}this._$Eh=new Map;for(let[e,i]of this.elementProperties){let r=this._$Eu(e,i);r!==void 0&&this._$Eh.set(r,e)}this.elementStyles=this.finalizeStyles(this.styles)}static finalizeStyles(t){let e=[];if(Array.isArray(t)){let i=new Set(t.flat(1/0).reverse());for(let r of i)e.unshift(pe(r))}else t!==void 0&&e.push(pe(t));return e}static _$Eu(t,e){let i=e.attribute;return i===!1?void 0:typeof i=="string"?i:typeof t=="string"?t.toLowerCase():void 0}constructor(){super(),this._$Ep=void 0,this.isUpdatePending=!1,this.hasUpdated=!1,this._$Em=null,this._$Ev()}_$Ev(){this._$ES=new Promise(t=>this.enableUpdating=t),this._$AL=new Map,this._$E_(),this.requestUpdate(),this.constructor.l?.forEach(t=>t(this))}addController(t){(this._$EO??=new Set).add(t),this.renderRoot!==void 0&&this.isConnected&&t.hostConnected?.()}removeController(t){this._$EO?.delete(t)}_$E_(){let t=new Map,e=this.constructor.elementProperties;for(let i of e.keys())this.hasOwnProperty(i)&&(t.set(i,this[i]),delete this[i]);t.size>0&&(this._$Ep=t)}createRenderRoot(){let t=this.shadowRoot??this.attachShadow(this.constructor.shadowRootOptions);return Le(t,this.constructor.elementStyles),t}connectedCallback(){this.renderRoot??=this.createRenderRoot(),this.enableUpdating(!0),this._$EO?.forEach(t=>t.hostConnected?.())}enableUpdating(t){}disconnectedCallback(){this._$EO?.forEach(t=>t.hostDisconnected?.())}attributeChangedCallback(t,e,i){this._$AK(t,i)}_$ET(t,e){let i=this.constructor.elementProperties.get(t),r=this.constructor._$Eu(t,i);if(r!==void 0&&i.reflect===!0){let n=(i.converter?.toAttribute!==void 0?i.converter:ue).toAttribute(e,i.type);this._$Em=t,n==null?this.removeAttribute(r):this.setAttribute(r,n),this._$Em=null}}_$AK(t,e){let i=this.constructor,r=i._$Eh.get(t);if(r!==void 0&&this._$Em!==r){let n=i.getPropertyOptions(r),a=typeof n.converter=="function"?{fromAttribute:n.converter}:n.converter?.fromAttribute!==void 0?n.converter:ue;this._$Em=r;let l=a.fromAttribute(e,n.type);this[r]=l??this._$Ej?.get(r)??l,this._$Em=null}}requestUpdate(t,e,i,r=!1,n){if(t!==void 0){let a=this.constructor;if(r===!1&&(n=this[t]),i??=a.getPropertyOptions(t),!((i.hasChanged??De)(n,e)||i.useDefault&&i.reflect&&n===this._$Ej?.get(t)&&!this.hasAttribute(a._$Eu(t,i))))return;this.C(t,e,i)}this.isUpdatePending===!1&&(this._$ES=this._$EP())}C(t,e,{useDefault:i,reflect:r,wrapped:n},a){i&&!(this._$Ej??=new Map).has(t)&&(this._$Ej.set(t,a??e??this[t]),n!==!0||a!==void 0)||(this._$AL.has(t)||(this.hasUpdated||i||(e=void 0),this._$AL.set(t,e)),r===!0&&this._$Em!==t&&(this._$Eq??=new Set).add(t))}async _$EP(){this.isUpdatePending=!0;try{await this._$ES}catch(e){Promise.reject(e)}let t=this.scheduleUpdate();return t!=null&&await t,!this.isUpdatePending}scheduleUpdate(){return this.performUpdate()}performUpdate(){if(!this.isUpdatePending)return;if(!this.hasUpdated){if(this.renderRoot??=this.createRenderRoot(),this._$Ep){for(let[r,n]of this._$Ep)this[r]=n;this._$Ep=void 0}let i=this.constructor.elementProperties;if(i.size>0)for(let[r,n]of i){let{wrapped:a}=n,l=this[r];a!==!0||this._$AL.has(r)||l===void 0||this.C(r,void 0,n,l)}}let t=!1,e=this._$AL;try{t=this.shouldUpdate(e),t?(this.willUpdate(e),this._$EO?.forEach(i=>i.hostUpdate?.()),this.update(e)):this._$EM()}catch(i){throw t=!1,this._$EM(),i}t&&this._$AE(e)}willUpdate(t){}_$AE(t){this._$EO?.forEach(e=>e.hostUpdated?.()),this.hasUpdated||(this.hasUpdated=!0,this.firstUpdated(t)),this.updated(t)}_$EM(){this._$AL=new Map,this.isUpdatePending=!1}get updateComplete(){return this.getUpdateComplete()}getUpdateComplete(){return this._$ES}shouldUpdate(t){return!0}update(t){this._$Eq&&=this._$Eq.forEach(e=>this._$ET(e,this[e])),this._$EM()}updated(t){}firstUpdated(t){}};S.elementStyles=[],S.shadowRootOptions={mode:"open"},S[B("elementProperties")]=new Map,S[B("finalized")]=new Map,$t?.({ReactiveElement:S}),(re.reactiveElementVersions??=[]).push("2.1.2");var fe=globalThis,Oe=s=>s,se=fe.trustedTypes,ze=se?se.createPolicy("lit-html",{createHTML:s=>s}):void 0,Ie="$lit$",E=`lit$${Math.random().toFixed(9).slice(2)}$`,Be="?"+E,xt=`<${Be}>`,D=document,q=()=>D.createComment(""),Z=s=>s===null||typeof s!="object"&&typeof s!="function",ye=Array.isArray,kt=s=>ye(s)||typeof s?.[Symbol.iterator]=="function",he=`[ 	
\f\r]`,G=/<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g,He=/-->/g,Ve=/>/g,P=RegExp(`>|${he}(?:([^\\s"'>=/]+)(${he}*=${he}*(?:[^ 	
\f\r"'\`<>=]|("|')|))|$)`,"g"),Ue=/'/g,We=/"/g,Ge=/^(?:script|style|textarea|title)$/i,we=s=>(t,...e)=>({_$litType$:s,strings:t,values:e}),d=we(1),w=we(2),Ht=we(3),O=Symbol.for("lit-noChange"),u=Symbol.for("lit-nothing"),Fe=new WeakMap,R=D.createTreeWalker(D,129);function qe(s,t){if(!ye(s)||!s.hasOwnProperty("raw"))throw Error("invalid template strings array");return ze!==void 0?ze.createHTML(t):t}var St=(s,t)=>{let e=s.length-1,i=[],r,n=t===2?"<svg>":t===3?"<math>":"",a=G;for(let l=0;l<e;l++){let o=s[l],c,p,g=-1,m=0;for(;m<o.length&&(a.lastIndex=m,p=a.exec(o),p!==null);)m=a.lastIndex,a===G?p[1]==="!--"?a=He:p[1]!==void 0?a=Ve:p[2]!==void 0?(Ge.test(p[2])&&(r=RegExp("</"+p[2],"g")),a=P):p[3]!==void 0&&(a=P):a===P?p[0]===">"?(a=r??G,g=-1):p[1]===void 0?g=-2:(g=a.lastIndex-p[2].length,c=p[1],a=p[3]===void 0?P:p[3]==='"'?We:Ue):a===We||a===Ue?a=P:a===He||a===Ve?a=G:(a=P,r=void 0);let _=a===P&&s[l+1].startsWith("/>")?" ":"";n+=a===G?o+xt:g>=0?(i.push(c),o.slice(0,g)+Ie+o.slice(g)+E+_):o+E+(g===-2?l:_)}return[qe(s,n+(s[e]||"<?>")+(t===2?"</svg>":t===3?"</math>":"")),i]},K=class s{constructor({strings:t,_$litType$:e},i){let r;this.parts=[];let n=0,a=0,l=t.length-1,o=this.parts,[c,p]=St(t,e);if(this.el=s.createElement(c,i),R.currentNode=this.el.content,e===2||e===3){let g=this.el.content.firstChild;g.replaceWith(...g.childNodes)}for(;(r=R.nextNode())!==null&&o.length<l;){if(r.nodeType===1){if(r.hasAttributes())for(let g of r.getAttributeNames())if(g.endsWith(Ie)){let m=p[a++],_=r.getAttribute(g).split(E),v=/([.?@])?(.*)/.exec(m);o.push({type:1,index:n,name:v[2],strings:_,ctor:v[1]==="."?me:v[1]==="?"?be:v[1]==="@"?ve:V}),r.removeAttribute(g)}else g.startsWith(E)&&(o.push({type:6,index:n}),r.removeAttribute(g));if(Ge.test(r.tagName)){let g=r.textContent.split(E),m=g.length-1;if(m>0){r.textContent=se?se.emptyScript:"";for(let _=0;_<m;_++)r.append(g[_],q()),R.nextNode(),o.push({type:2,index:++n});r.append(g[m],q())}}}else if(r.nodeType===8)if(r.data===Be)o.push({type:2,index:n});else{let g=-1;for(;(g=r.data.indexOf(E,g+1))!==-1;)o.push({type:7,index:n}),g+=E.length-1}n++}}static createElement(t,e){let i=D.createElement("template");return i.innerHTML=t,i}};function H(s,t,e=s,i){if(t===O)return t;let r=i!==void 0?e._$Co?.[i]:e._$Cl,n=Z(t)?void 0:t._$litDirective$;return r?.constructor!==n&&(r?._$AO?.(!1),n===void 0?r=void 0:(r=new n(s),r._$AT(s,e,i)),i!==void 0?(e._$Co??=[])[i]=r:e._$Cl=r),r!==void 0&&(t=H(s,r._$AS(s,t.values),r,i)),t}var ge=class{constructor(t,e){this._$AV=[],this._$AN=void 0,this._$AD=t,this._$AM=e}get parentNode(){return this._$AM.parentNode}get _$AU(){return this._$AM._$AU}u(t){let{el:{content:e},parts:i}=this._$AD,r=(t?.creationScope??D).importNode(e,!0);R.currentNode=r;let n=R.nextNode(),a=0,l=0,o=i[0];for(;o!==void 0;){if(a===o.index){let c;o.type===2?c=new X(n,n.nextSibling,this,t):o.type===1?c=new o.ctor(n,o.name,o.strings,this,t):o.type===6&&(c=new _e(n,this,t)),this._$AV.push(c),o=i[++l]}a!==o?.index&&(n=R.nextNode(),a++)}return R.currentNode=D,r}p(t){let e=0;for(let i of this._$AV)i!==void 0&&(i.strings!==void 0?(i._$AI(t,i,e),e+=i.strings.length-2):i._$AI(t[e])),e++}},X=class s{get _$AU(){return this._$AM?._$AU??this._$Cv}constructor(t,e,i,r){this.type=2,this._$AH=u,this._$AN=void 0,this._$AA=t,this._$AB=e,this._$AM=i,this.options=r,this._$Cv=r?.isConnected??!0}get parentNode(){let t=this._$AA.parentNode,e=this._$AM;return e!==void 0&&t?.nodeType===11&&(t=e.parentNode),t}get startNode(){return this._$AA}get endNode(){return this._$AB}_$AI(t,e=this){t=H(this,t,e),Z(t)?t===u||t==null||t===""?(this._$AH!==u&&this._$AR(),this._$AH=u):t!==this._$AH&&t!==O&&this._(t):t._$litType$!==void 0?this.$(t):t.nodeType!==void 0?this.T(t):kt(t)?this.k(t):this._(t)}O(t){return this._$AA.parentNode.insertBefore(t,this._$AB)}T(t){this._$AH!==t&&(this._$AR(),this._$AH=this.O(t))}_(t){this._$AH!==u&&Z(this._$AH)?this._$AA.nextSibling.data=t:this.T(D.createTextNode(t)),this._$AH=t}$(t){let{values:e,_$litType$:i}=t,r=typeof i=="number"?this._$AC(t):(i.el===void 0&&(i.el=K.createElement(qe(i.h,i.h[0]),this.options)),i);if(this._$AH?._$AD===r)this._$AH.p(e);else{let n=new ge(r,this),a=n.u(this.options);n.p(e),this.T(a),this._$AH=n}}_$AC(t){let e=Fe.get(t.strings);return e===void 0&&Fe.set(t.strings,e=new K(t)),e}k(t){ye(this._$AH)||(this._$AH=[],this._$AR());let e=this._$AH,i,r=0;for(let n of t)r===e.length?e.push(i=new s(this.O(q()),this.O(q()),this,this.options)):i=e[r],i._$AI(n),r++;r<e.length&&(this._$AR(i&&i._$AB.nextSibling,r),e.length=r)}_$AR(t=this._$AA.nextSibling,e){for(this._$AP?.(!1,!0,e);t!==this._$AB;){let i=Oe(t).nextSibling;Oe(t).remove(),t=i}}setConnected(t){this._$AM===void 0&&(this._$Cv=t,this._$AP?.(t))}},V=class{get tagName(){return this.element.tagName}get _$AU(){return this._$AM._$AU}constructor(t,e,i,r,n){this.type=1,this._$AH=u,this._$AN=void 0,this.element=t,this.name=e,this._$AM=r,this.options=n,i.length>2||i[0]!==""||i[1]!==""?(this._$AH=Array(i.length-1).fill(new String),this.strings=i):this._$AH=u}_$AI(t,e=this,i,r){let n=this.strings,a=!1;if(n===void 0)t=H(this,t,e,0),a=!Z(t)||t!==this._$AH&&t!==O,a&&(this._$AH=t);else{let l=t,o,c;for(t=n[0],o=0;o<n.length-1;o++)c=H(this,l[i+o],e,o),c===O&&(c=this._$AH[o]),a||=!Z(c)||c!==this._$AH[o],c===u?t=u:t!==u&&(t+=(c??"")+n[o+1]),this._$AH[o]=c}a&&!r&&this.j(t)}j(t){t===u?this.element.removeAttribute(this.name):this.element.setAttribute(this.name,t??"")}},me=class extends V{constructor(){super(...arguments),this.type=3}j(t){this.element[this.name]=t===u?void 0:t}},be=class extends V{constructor(){super(...arguments),this.type=4}j(t){this.element.toggleAttribute(this.name,!!t&&t!==u)}},ve=class extends V{constructor(t,e,i,r,n){super(t,e,i,r,n),this.type=5}_$AI(t,e=this){if((t=H(this,t,e,0)??u)===O)return;let i=this._$AH,r=t===u&&i!==u||t.capture!==i.capture||t.once!==i.once||t.passive!==i.passive,n=t!==u&&(i===u||r);r&&this.element.removeEventListener(this.name,this,i),n&&this.element.addEventListener(this.name,this,t),this._$AH=t}handleEvent(t){typeof this._$AH=="function"?this._$AH.call(this.options?.host??this.element,t):this._$AH.handleEvent(t)}},_e=class{constructor(t,e,i){this.element=t,this.type=6,this._$AN=void 0,this._$AM=e,this.options=i}get _$AU(){return this._$AM._$AU}_$AI(t){H(this,t)}};var At=fe.litHtmlPolyfillSupport;At?.(K,X),(fe.litHtmlVersions??=[]).push("3.3.3");var Ze=(s,t,e)=>{let i=e?.renderBefore??t,r=i._$litPart$;if(r===void 0){let n=e?.renderBefore??null;i._$litPart$=r=new X(t.insertBefore(q(),n),n,void 0,e??{})}return r._$AI(s),r};var $e=globalThis,$=class extends S{constructor(){super(...arguments),this.renderOptions={host:this},this._$Do=void 0}createRenderRoot(){let t=super.createRenderRoot();return this.renderOptions.renderBefore??=t.firstChild,t}update(t){let e=this.render();this.hasUpdated||(this.renderOptions.isConnected=this.isConnected),super.update(t),this._$Do=Ze(e,this.renderRoot,this.renderOptions)}connectedCallback(){super.connectedCallback(),this._$Do?.setConnected(!0)}disconnectedCallback(){super.disconnectedCallback(),this._$Do?.setConnected(!1)}render(){return O}};$._$litElement$=!0,$.finalized=!0,$e.litElementHydrateSupport?.({LitElement:$});var Ct=$e.litElementPolyfillSupport;Ct?.({LitElement:$});($e.litElementVersions??=[]).push("4.2.2");function Et(){let s=new Intl.DateTimeFormat(void 0,{hour:"numeric"}).resolvedOptions().hourCycle;return s==="h11"||s==="h12"?"h12":"h23"}function Ke(s,t,e){let i=s?.language||t||"en",r={language:i,system:void 0,comma_decimal:"en-US",decimal_comma:"de",space_comma:"fr",none:i},n=s?.number_format??"language",a=s?.time_format??"language",l;a==="12"?l="h12":a==="24"?l="h23":a==="system"&&(l=Et());let o=s?.time_zone==="local"?Intl.DateTimeFormat().resolvedOptions().timeZone:e;return{lang:i,numberLocale:n in r?r[n]:i,grouping:n!=="none",hourCycle:l,timeZone:o||e}}function ne(s){return s&&typeof s=="object"?s:{lang:s||"en",numberLocale:s||"en",grouping:!0,hourCycle:void 0,timeZone:"UTC"}}function U(s,t,e){let i=ne(t);return s.toLocaleString(i.numberLocale,{...e,useGrouping:i.grouping})}function x(s,t="en"){return s==null||Number.isNaN(s)?"\u2013":`\u20AC ${U(s,t,{minimumFractionDigits:3,maximumFractionDigits:3})}`}function y(s,t="en"){return s==null||Number.isNaN(s)?"\u2013":Math.abs(s)>=1e3?`${U(s/1e3,t,{maximumFractionDigits:2})} kW`:`${U(Math.round(s),t,{})} W`}function ae(s,t="en"){return s==null||Number.isNaN(s)?"\u2013":`\u20AC ${U(s,t,{minimumFractionDigits:2,maximumFractionDigits:2})}`}function Xe(s,t,e){let i=[],r=s.limits?.max_grid_import_w,n=s.limits?.max_grid_export_w,a=s.readings?.bms_charge_limit_w,l=s.readings?.max_feed_in_w;return r&&i.push([e("limit.import"),y(r,t)]),n&&i.push([e("limit.export"),y(n,t)]),a&&i.push([e("limit.bms"),y(a,t)]),typeof l=="number"&&!Number.isNaN(l)&&i.push([e("limit.feed_in"),l<0?e("limit.unlimited"):y(l,t)]),i}function T(s,t=1,e="",i="en"){if(s==null||Number.isNaN(s))return"\u2013";let r=U(s,i,{maximumFractionDigits:t,minimumFractionDigits:0});return e?`${r} ${e}`:r}function Ye(s){return{hour:"2-digit",minute:"2-digit",timeZone:s.timeZone,...s.hourCycle?{hourCycle:s.hourCycle}:{}}}function xe(s,t){return s?new Date(s).toLocaleTimeString(t.lang,Ye(t)):"\u2013"}function ke(s,t){return s?new Date(s).toLocaleString(t.lang,{weekday:"short",...Ye(t)}):"\u2013"}function Je(s,t){return new Date(s).toLocaleTimeString(t.lang,{hour:t.hourCycle==="h23"?"2-digit":"numeric",timeZone:t.timeZone,...t.hourCycle?{hourCycle:t.hourCycle}:{}})}function Qe(s,t){let e=new Intl.DateTimeFormat("en-CA",{timeZone:t,year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date(s)),i=r=>e.find(n=>n.type===r)?.value??"";return`${i("year")}-${i("month")}-${i("day")}`}function W(s){return new Date(s).toISOString().replace(".000Z","+00:00")}function et(s,t=[]){let e=s.flatMap(a=>[a.buy,a.sell]).filter(a=>a!=null).concat(t);if(!e.length)return{min:0,max:.5};let i=Math.min(0,...e),r=Math.max(0,...e),n=(r-i)*.08||.05;return i=i<0?i-n:0,r=r+n,{min:i,max:r}}function tt(s,t,e){return e-(s-t.min)/(t.max-t.min)*e}function it(s,t){let e=new Map;for(let[i,r]of Object.entries(s)){let n=Tt(i,t),a=e.get(n)??{};for(let[l,o]of Object.entries(r))a[l]=(a[l]??0)+(o??0);e.set(n,a)}return[...e.entries()].sort(([i],[r])=>i.localeCompare(r)).map(([i,r])=>({key:i,values:r}))}function Tt(s,t){if(t==="day")return s;if(t==="month")return s.slice(0,7);if(t==="year")return s.slice(0,4);let e=new Date(`${s}T12:00:00Z`),i=(e.getUTCDay()+6)%7;e.setUTCDate(e.getUTCDate()-i+3);let r=new Date(Date.UTC(e.getUTCFullYear(),0,4)),n=1+Math.round(((e.getTime()-r.getTime())/864e5-3+(r.getUTCDay()+6)%7)/7);return`${e.getUTCFullYear()}-W${String(n).padStart(2,"0")}`}function rt(s){return s.action==="charge"?"charge":s.action==="sell"?"sell":s.rejected.some(t=>t==="manual_block"||t==="blocked_window")?"blocked":s.candidate&&s.rejected.length?"rejected":"idle"}function st(s,t,e="en"){return U(s,e,{minimumFractionDigits:t,maximumFractionDigits:t})}function Se(s,t="en"){let e=Math.max(0,Math.round(s*15)),i=Math.floor(e/60),r=e%60,n=ne(t).lang.startsWith("nl")?"u":"h";return i?r?`${i} ${n} ${r} min`:`${i} ${n}`:`${r} min`}function Ae(s,t,e="en"){let i=ne(e);if(t==="day")return new Date(`${s}T12:00:00Z`).toLocaleDateString(i.lang,{weekday:"short",day:"numeric",month:"short",timeZone:"UTC"});if(t==="week"){let[r,n]=s.split("-W");return`wk ${Number(n)} \xB7 ${r}`}return t==="month"?new Date(`${s}-15T12:00:00Z`).toLocaleDateString(i.lang,{month:"short",year:"numeric",timeZone:"UTC"}):s}function nt(s,t="en"){let e=new Date(`${s}T12:00:00Z`);return Number.isNaN(e.getTime())?s:e.toLocaleDateString(ne(t).lang,{day:"numeric",month:"long",year:"numeric",timeZone:"UTC"})}function at(s,t=38){for(let e of[1,2,3,6,12])if(s*4*e>=t)return e;return 24}var A=170,z=34,jt=2,Ce=5,Ee={charge:"var(--vse-charge)",sell:"var(--vse-sell)",idle:"var(--vse-idle)",blocked:"var(--vse-blocked)",rejected:"var(--vse-rejected)"};function Mt(s){let t=s.max-s.min,e=t>.8?.2:t>.4?.1:t>.2?.05:.02,i=[];for(let r=Math.ceil(s.min/e)*e;r<=s.max+1e-9;r+=e)i.push(Math.round(r*1e3)/1e3);return i}function ot(s){let{slots:t}=s,e=Math.max(t.length,1),i=Math.max(jt,(Math.max(s.width,200)-z-4)/e),r=i>=4?1:.5,n=Math.max(i-r,1),a=z+e*i+4,l=et(t,s.threshold!==null?[s.threshold]:[]),o=b=>tt(b,l,A),c=o(0),p=s.now?Date.parse(s.now):Date.now(),g=b=>z+b*i,m=t.map((b,f)=>b.sell===null?null:`${g(f)+n/2},${o(b.sell)}`).filter(Boolean).join(" "),_=null;t.forEach((b,f)=>{let N=Date.parse(b.start),L=Date.parse(b.end);p>=N&&p<L&&(_=g(f)+(p-N)/(L-N)*n)});let v=at(i),M=new Intl.DateTimeFormat("en-GB",{hour:"2-digit",minute:"2-digit",hourCycle:"h23",timeZone:s.loc.timeZone}),gt=t.map((b,f)=>({i:f,hm:M.format(new Date(b.start)),label:Je(b.start,s.loc)})).filter(({hm:b})=>b.endsWith(":00")&&Number(b.slice(0,2))%v===0),je=null;if(s.socForecast&&s.socForecast.length>1&&t.length){let b=Date.parse(t[0].start),f=Date.parse(t[t.length-1].end),N=f-b,L=s.socForecast.map(([ce,ee])=>{let C=Date.parse(ce);return C<b||C>f?null:`${z+(C-b)/N*(e*i)},${A-ee/100*A}`}).filter(Boolean).join(" ");je=w`<polyline points=${L} fill="none" stroke="var(--vse-soc)" stroke-width="1.5" stroke-dasharray="4 3" />`}return w`
    <svg viewBox="0 0 ${a} ${A+26}" width=${a} height=${A+26} class="chart" role="img">
      ${Mt(l).map(b=>w`
          <line x1=${z} x2=${a} y1=${o(b)} y2=${o(b)} class="grid ${b===0?"zero":""}" />
          <text x=${z-4} y=${o(b)+3} class="tick" text-anchor="end">${st(b,2,s.loc)}</text>`)}
      ${t.map((b,f)=>{if(b.buy===null)return null;let N=rt(b),L=Math.min(o(b.buy),c),ce=Math.max(Math.abs(o(b.buy)-c),1),ee=W(b.start),C=s.executed[ee];return w`
          <g class="slot ${b.past?"past":""} ${s.selected===ee?"selected":""}" @click=${()=>s.onSelect(b)}>
            <rect x=${g(f)-r/2} y="0" width=${n+r} height=${A+Ce+4} class="hit" />
            <rect x=${g(f)} y=${L} width=${n} height=${ce} fill=${Ee[N]} rx="1" />
            ${b.override?w`<circle cx=${g(f)+n/2} cy=${L-4} r="2" class="override" />`:null}
            ${C&&C!=="idle"&&C!=="none"?w`<rect x=${g(f)} y=${A+3} width=${n} height=${Ce} fill=${Ee[C]??Ee.idle} />`:null}
          </g>`})}
      <polyline points=${m} fill="none" stroke="var(--vse-sell-line)" stroke-width="1.5" />
      ${s.threshold!==null?w`<line x1=${z} x2=${a} y1=${o(s.threshold)} y2=${o(s.threshold)} class="threshold" />`:null}
      ${je}
      ${_!==null?w`<line x1=${_} x2=${_} y1="0" y2=${A+Ce+4} class="now" />`:null}
      ${gt.map(({i:b,label:f})=>w`<text x=${g(b)} y=${A+22} class="tick" text-anchor=${b===0?"start":"middle"}>${f}</text>`)}
    </svg>`}var lt={en:{"tab.overview":"Overview","tab.planning":"Planning","tab.settings":"Settings","tab.history":"History","tab.diagnostics":"Diagnostics",simulation:"Simulation \u2013 nothing is written to Victron",loading:"Loading\u2026",not_loaded:"Victron Smart ESS is not loaded.","action.charge":"Charging","action.sell":"Selling","action.idle":"Normal ESS","action.none":"Not controlling","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Manual","controller.dess":"Victron DESS","mode.auto":"Automatic","mode.normal_ess":"Normal ESS","mode.force_charge":"Force charge","mode.force_sell":"Force sell","mode.off":"Off","label.mode":"Mode","label.reason":"Reason","label.controller":"In control","label.soc":"State of charge","label.capacity":"Capacity","label.available":"Available","label.battery_power":"Battery power","label.grid_power":"Grid","label.pv_power":"Solar","label.ev_power":"EV charger","label.buy":"Buy price","label.sell":"Sell price","label.next_charge":"Next charge","label.next_sell":"Next sell","label.margin":"Expected margin today","label.setpoint":"Target setpoint","label.safety":"Safety","label.communication":"Communication","label.limits":"Active limits","label.individual":"Batteries","label.forecast":"SoC forecast (estimate, ignores load and PV)","label.avg_buy":"Avg buy","label.avg_sell":"Avg sell","label.min":"Cheapest","label.max":"Most expensive","label.charge_time":"Charge time","label.sell_time":"Sell time","label.threshold":"Absolute charge price","label.now":"Now","label.planned":"Planned","label.executed":"Executed","label.power":"Expected setpoint","label.why":"Why","label.blocked_by":"Not done because","label.override":"Manual override","label.today":"Today","label.tomorrow":"Tomorrow","label.both":"Today + tomorrow",tomorrow_unavailable:"Prices for tomorrow are not available yet.",no_prices:"No price data available.","legend.charge":"Charge","legend.sell":"Sell","legend.idle":"Normal ESS","legend.blocked":"Blocked","legend.rejected":"Rejected (financial)","legend.sell_price":"Sell price","control.market_trading":"Market trading","control.auto_charge":"Automatic charging","control.auto_sell":"Automatic selling","control.simulation":"Simulation",ok:"OK","status.ok":"OK","status.warning":"Warning","status.trading_blocked":"Trading blocked","status.blocked":"Control blocked","comm.ok":"OK","comm.problem":"Problem","section.now":"Now","section.prices":"Prices and plan","section.system":"System","section.control":"Control","label.of":"of","limit.import":"Max. grid import","limit.export":"Max. grid export","limit.bms":"BMS charge limit","limit.feed_in":"GX feed-in limit","limit.unlimited":"Unlimited","limit.none":"No limits reported","label.margin_plan":"Expected margin","label.margin_kwh":"Margin per kWh","section.day_prices":"Prices","section.day_plan":"Plan","note.netting":"Netting (salderingsregeling) is active until {date}. Until then the sell price equals the buy price, so the red sell line lies on top of the bars. From {date}: {model}.","note.sell_model":"Sell price: {model}.","hist.import":"Import","hist.export":"Export","hist.charged":"Charged","hist.discharged":"Discharged","hist.cost":"Cost","hist.revenue":"Revenue","hist.cycles":"Cycles","hist.period":"Period","diag.card":"Card","diag.action":"Action","diag.provider":"Price source","diag.price_entity":"Price sensor","diag.quarters":"Quarters with prices","diag.buy_basis":"Buy price basis","diag.sell_basis":"Sell price basis","diag.age":"Age","method.temporary":"Temporary (RAM)","method.permanent":"Permanent (flash)","basis.provider_all_in":"Provider price (all-in)","basis.netting":"Netting (same as buy price)","basis.formula_fallback":"Formula (no provider feed-in price)","basis.missing":"Missing","basis.missing_market":"Missing market price","override.auto":"Auto","override.charge":"Charge","override.sell":"Sell","override.idle":"Normal","override.block":"Block",admin_only:"Only administrators can change settings.",saved:"Saved",reset:"Restore defaults",clear_overrides:"Clear manual overrides","group.strategy":"Trading strategy","group.battery":"Battery","group.power":"Power","group.prices":"Energy prices","group.advanced":"Advanced","group.notifications":"Notifications","history.measured":"Measured","history.calculated":"Calculated (meter \xD7 price of that quarter)","history.empty":"No history recorded yet. Configure the grid import/export meters and battery power sensor to collect data.","history.note":"Grid import/export are totals for the whole site and are not attributed to the battery. Trading profit and self-consumption savings are not yet calculated (in development).","period.day":"Day","period.week":"Week","period.month":"Month","period.year":"Year","field.grid_import_kwh":"Grid import (kWh)","field.grid_export_kwh":"Grid export (kWh)","field.import_cost_eur":"Import cost (\u20AC)","field.export_revenue_eur":"Export revenue (\u20AC)","field.battery_charged_kwh":"Battery charged (kWh)","field.battery_discharged_kwh":"Battery discharged (kWh)","field.charge_minutes":"Active charging (min)","field.sell_minutes":"Active selling (min)","field.cycles":"Equivalent full cycles","diag.entities":"Selected entities","diag.actuator":"Victron control","diag.issues":"Safety conditions","diag.decision":"Last decision","diag.prices":"Price data","diag.copy":"Copy diagnostics","diag.copied":"Copied to clipboard","diag.download_hint":"Full export: Settings \u2192 Devices & services \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Download diagnostics (sensitive data removed).","diag.version":"Version","diag.method":"Control method","diag.desired":"Desired setpoint","diag.written":"Last written","diag.readback":"Reported back","diag.failures":"Write failures","diag.mismatches":"Feedback mismatches","diag.last_error":"Last error","diag.dess":"DESS state","diag.none":"None","editor.entry":"Installation","editor.view":"View","editor.title":"Title","view.full":"All tabs"},nl:{"tab.overview":"Overzicht","tab.planning":"Planning","tab.settings":"Instellingen","tab.history":"Historie","tab.diagnostics":"Diagnostiek",simulation:"Simulatie \u2013 er wordt niets naar Victron geschreven",loading:"Laden\u2026",not_loaded:"Victron Smart ESS is niet geladen.","action.charge":"Laden","action.sell":"Verkopen","action.idle":"Normaal ESS","action.none":"Geen aansturing","controller.victron_smart_ess":"Victron Smart ESS","controller.victron_ess":"Victron ESS","controller.manual":"Handmatig","controller.dess":"Victron DESS","mode.auto":"Automatisch","mode.normal_ess":"Normaal ESS","mode.force_charge":"Geforceerd laden","mode.force_sell":"Geforceerd verkopen","mode.off":"Uit","label.mode":"Modus","label.reason":"Reden","label.controller":"Regie bij","label.soc":"Laadtoestand","label.capacity":"Capaciteit","label.available":"Beschikbaar","label.battery_power":"Accuvermogen","label.grid_power":"Net","label.pv_power":"Zon","label.ev_power":"Laadpaal","label.buy":"Inkoopprijs","label.sell":"Terugleverprijs","label.next_charge":"Volgende laadactie","label.next_sell":"Volgende verkoop","label.margin":"Verwachte marge vandaag","label.setpoint":"Gewenst setpoint","label.safety":"Veiligheid","label.communication":"Communicatie","label.limits":"Actieve begrenzingen","label.individual":"Accu's","label.forecast":"SoC-voorspelling (schatting, zonder verbruik en zon)","label.avg_buy":"Gem. inkoop","label.avg_sell":"Gem. verkoop","label.min":"Goedkoopst","label.max":"Duurst","label.charge_time":"Laadduur","label.sell_time":"Verkoopduur","label.threshold":"Absolute laadprijs","label.now":"Nu","label.planned":"Gepland","label.executed":"Uitgevoerd","label.power":"Verwacht setpoint","label.why":"Waarom","label.blocked_by":"Niet uitgevoerd omdat","label.override":"Handmatig aanpassen","label.today":"Vandaag","label.tomorrow":"Morgen","label.both":"Vandaag + morgen",tomorrow_unavailable:"Prijzen voor morgen zijn nog niet beschikbaar.",no_prices:"Geen prijsgegevens beschikbaar.","legend.charge":"Laden","legend.sell":"Verkopen","legend.idle":"Normaal ESS","legend.blocked":"Geblokkeerd","legend.rejected":"Afgewezen (financieel)","legend.sell_price":"Verkoopprijs","control.market_trading":"Markthandel","control.auto_charge":"Automatisch laden","control.auto_sell":"Automatisch verkopen","control.simulation":"Simulatie",ok:"OK","status.ok":"In orde","status.warning":"Waarschuwing","status.trading_blocked":"Handel geblokkeerd","status.blocked":"Aansturing geblokkeerd","comm.ok":"In orde","comm.problem":"Probleem","section.now":"Nu","section.prices":"Prijzen en planning","section.system":"Systeem","section.control":"Bediening","label.of":"van","limit.import":"Max. netafname","limit.export":"Max. teruglevering","limit.bms":"BMS-laadlimiet","limit.feed_in":"GX-terugleverlimiet","limit.unlimited":"Onbeperkt","limit.none":"Geen limieten gemeld","label.margin_plan":"Verwachte marge","label.margin_kwh":"Marge per kWh","section.day_prices":"Prijzen","section.day_plan":"Plan","note.netting":"De salderingsregeling is actief tot {date}. Tot dan is de terugleverprijs gelijk aan de inkoopprijs, daarom valt de rode terugleverlijn over de staven. Vanaf {date}: {model}.","note.sell_model":"Terugleverprijs: {model}.","hist.import":"Afname","hist.export":"Teruglevering","hist.charged":"Geladen","hist.discharged":"Ontladen","hist.cost":"Kosten","hist.revenue":"Opbrengst","hist.cycles":"Cycli","hist.period":"Periode","diag.card":"Kaart","diag.action":"Actie","diag.provider":"Prijsbron","diag.price_entity":"Prijssensor","diag.quarters":"Kwartieren met prijzen","diag.buy_basis":"Basis inkoopprijs","diag.sell_basis":"Basis terugleverprijs","diag.age":"Leeftijd","method.temporary":"Tijdelijk (RAM)","method.permanent":"Permanent (flash)","basis.provider_all_in":"Prijs van provider (all-in)","basis.netting":"Saldering (gelijk aan inkoopprijs)","basis.formula_fallback":"Formule (geen terugleverprijs van provider)","basis.missing":"Ontbreekt","basis.missing_market":"Marktprijs ontbreekt","override.auto":"Auto","override.charge":"Laden","override.sell":"Verkopen","override.idle":"Normaal","override.block":"Blokkeren",admin_only:"Alleen beheerders kunnen instellingen wijzigen.",saved:"Opgeslagen",reset:"Standaardwaarden herstellen",clear_overrides:"Handmatige aanpassingen wissen","group.strategy":"Handelsstrategie","group.battery":"Accu","group.power":"Vermogen","group.prices":"Energieprijzen","group.advanced":"Geavanceerd","group.notifications":"Notificaties","history.measured":"Gemeten","history.calculated":"Berekend (meter \xD7 prijs van dat kwartier)","history.empty":"Nog geen historie vastgelegd. Configureer de netimport-/exportmeters en de accuvermogensensor om gegevens te verzamelen.","history.note":"Netimport/-export zijn totalen voor de hele aansluiting en worden niet aan de accu toegerekend. Handelswinst en besparing door eigen verbruik worden nog niet berekend (in ontwikkeling).","period.day":"Dag","period.week":"Week","period.month":"Maand","period.year":"Jaar","field.grid_import_kwh":"Netimport (kWh)","field.grid_export_kwh":"Netexport (kWh)","field.import_cost_eur":"Inkoopkosten (\u20AC)","field.export_revenue_eur":"Terugleveropbrengst (\u20AC)","field.battery_charged_kwh":"Accu geladen (kWh)","field.battery_discharged_kwh":"Accu ontladen (kWh)","field.charge_minutes":"Actief laden (min)","field.sell_minutes":"Actief verkopen (min)","field.cycles":"Equivalente volledige cycli","diag.entities":"Geselecteerde entiteiten","diag.actuator":"Victron-aansturing","diag.issues":"Veiligheidsvoorwaarden","diag.decision":"Laatste beslissing","diag.prices":"Prijsgegevens","diag.copy":"Diagnostiek kopi\xEBren","diag.copied":"Gekopieerd naar klembord","diag.download_hint":"Volledige export: Instellingen \u2192 Apparaten & diensten \u2192 Victron Smart ESS \u2192 \u22EE \u2192 Diagnostiek downloaden (gevoelige gegevens verwijderd).","diag.version":"Versie","diag.method":"Aansturingsmethode","diag.desired":"Gewenst setpoint","diag.written":"Laatst geschreven","diag.readback":"Teruggemeld","diag.failures":"Schrijffouten","diag.mismatches":"Afwijkende terugmeldingen","diag.last_error":"Laatste fout","diag.dess":"DESS-status","diag.none":"Geen","editor.entry":"Installatie","editor.view":"Weergave","editor.title":"Titel","view.full":"Alle tabbladen"}},ct={en:{cheapest_quarter:"one of the cheapest quarters",most_expensive_quarter:"one of the most expensive quarters",trade_margin_ok:"trading margin above minimum",self_use_value_ok:"cheaper than expected future buy price",absolute_cheap_price:"price at or below absolute charge price",manual_override:"manual override",manual_block:"manually blocked",blocked_window:"blocked time window",margin_too_low:"margin too low",no_future_value:"no future sell or self-use value",better_for_self_use:"worth more for own use later",strategy_no_sell:"strategy does not sell",auto_sell_disabled:"automatic selling off",auto_charge_disabled:"automatic charging off",mode_off:"integration switched off",mode_normal_ess:"normal ESS mode",force_charge:"forced charge",force_sell:"forced sell",force_expired:"forced action ended",market_trading_off:"market trading off",trading_blocked:"trading blocked by safety",safety_block:"control blocked by safety",dess_active:"Victron Dynamic ESS active",no_plan_for_now:"no price for the current quarter",no_action_planned:"no action planned",above_restart_soc:"SoC above restart threshold",max_soc_reached:"maximum SoC reached",min_sell_soc_reached:"minimum sell SoC reached",below_restart_sell_soc:"SoC below sell restart threshold",soc_unknown:"SoC unknown",soc_invalid:"SoC invalid",soc_stale:"SoC outdated",individual_soc_unavailable:"individual battery SoC unavailable",price_unavailable:"current price unavailable",dess_state_unknown:"DESS state unknown",limits_not_confirmed:"installation limits not confirmed",setpoint_entity_unavailable:"setpoint entity unavailable",write_failures:"setpoint writes failing",readback_mismatch:"setpoint feedback differs",battery_temp_unavailable:"battery temperature unavailable",battery_temp_out_of_range:"battery temperature out of range",grid_power_unavailable:"grid power unavailable",planned_charge:"planned charge",planned_sell:"planned sell",tomorrow_prices_unavailable:"tomorrow's prices not yet available",manual_strategy:"manual strategy: only manual quarters are executed"},nl:{cheapest_quarter:"een van de goedkoopste kwartieren",most_expensive_quarter:"een van de duurste kwartieren",trade_margin_ok:"handelsmarge boven minimum",self_use_value_ok:"goedkoper dan verwachte toekomstige inkoopprijs",absolute_cheap_price:"prijs op of onder absolute laadprijs",manual_override:"handmatig ingesteld",manual_block:"handmatig geblokkeerd",blocked_window:"geblokkeerd tijdvak",margin_too_low:"marge te laag",no_future_value:"geen toekomstige verkoop- of eigen-gebruikwaarde",better_for_self_use:"later meer waard voor eigen verbruik",strategy_no_sell:"strategie verkoopt niet",auto_sell_disabled:"automatisch verkopen uit",auto_charge_disabled:"automatisch laden uit",mode_off:"integratie uitgeschakeld",mode_normal_ess:"normale ESS-modus",force_charge:"geforceerd laden",force_sell:"geforceerd verkopen",force_expired:"geforceerde actie be\xEBindigd",market_trading_off:"markthandel uit",trading_blocked:"handel geblokkeerd door veiligheid",safety_block:"aansturing geblokkeerd door veiligheid",dess_active:"Victron Dynamic ESS actief",no_plan_for_now:"geen prijs voor het huidige kwartier",no_action_planned:"geen actie gepland",above_restart_soc:"SoC boven herstartgrens",max_soc_reached:"maximale SoC bereikt",min_sell_soc_reached:"minimale verkoop-SoC bereikt",below_restart_sell_soc:"SoC onder herstartgrens verkopen",soc_unknown:"SoC onbekend",soc_invalid:"SoC ongeldig",soc_stale:"SoC verouderd",individual_soc_unavailable:"individuele accu-SoC niet beschikbaar",price_unavailable:"actuele prijs niet beschikbaar",dess_state_unknown:"DESS-status onbekend",limits_not_confirmed:"installatielimieten niet bevestigd",setpoint_entity_unavailable:"setpoint-entiteit niet beschikbaar",write_failures:"schrijven setpoint mislukt",readback_mismatch:"terugmelding setpoint wijkt af",battery_temp_unavailable:"accutemperatuur niet beschikbaar",battery_temp_out_of_range:"accutemperatuur buiten bereik",grid_power_unavailable:"netvermogen niet beschikbaar",planned_charge:"geplande laadactie",planned_sell:"geplande verkoop",tomorrow_prices_unavailable:"prijzen voor morgen nog niet beschikbaar",manual_strategy:"handmatige strategie: alleen handmatige kwartieren worden uitgevoerd"}};function oe(s){return s&&s.toLowerCase().startsWith("nl")?"nl":"en"}function j(s,t){return lt[s][t]??lt.en[t]??t}function k(s,t){let[e]=t.split(":");return ct[s][e]??ct.en[e]??t}var Nt=["full","overview","planning","settings","history","diagnostics"],Y=class extends ${constructor(){super(...arguments);this._entries=[]}setConfig(e){this._config=e}connectedCallback(){super.connectedCallback(),this._load()}async _load(){if(this.hass)try{this._entries=await this.hass.callWS({type:"victron_smart_ess/entries"})}catch{this._entries=[]}}updated(e){e.has("hass")&&!this._entries.length&&this._load()}_set(e,i){if(!this._config)return;let r={...this._config,[e]:i||void 0};this._config=r,this.dispatchEvent(new CustomEvent("config-changed",{detail:{config:r},bubbles:!0,composed:!0}))}render(){let e=oe(this.hass?.locale?.language??this.hass?.language),i=this._config??{type:"custom:victron-smart-ess-card"};return d`
      <label>${j(e,"editor.entry")}
        <select @change=${r=>this._set("entry_id",r.target.value)}>
          <option value="" ?selected=${!i.entry_id}>—</option>
          ${this._entries.map(r=>d`<option value=${r.entry_id} ?selected=${i.entry_id===r.entry_id}>${r.title}</option>`)}
        </select>
      </label>
      <label>${j(e,"editor.view")}
        <select @change=${r=>this._set("view",r.target.value)}>
          ${Nt.map(r=>d`<option value=${r} ?selected=${(i.view??"full")===r}>${r==="full"?j(e,"view.full"):j(e,`tab.${r}`)}</option>`)}
        </select>
      </label>
      <label>${j(e,"editor.title")}
        <input type="text" .value=${i.title??""} @change=${r=>this._set("title",r.target.value)} />
      </label>
    `}};Y.properties={hass:{attribute:!1},_config:{state:!0},_entries:{state:!0}},Y.styles=I`
    :host { display: flex; flex-direction: column; gap: 12px; }
    label { display: flex; flex-direction: column; gap: 4px; font-size: 0.9em; }
    select, input { font: inherit; padding: 6px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); }
  `;customElements.get("victron-smart-ess-card-editor")||customElements.define("victron-smart-ess-card-editor",Y);var h=(s,t,e,i,r,n={})=>({key:s,group:t,type:e,label:{en:i[0],nl:i[1]},help:{en:r[0],nl:r[1]},...n}),Te={max_self_consumption:{en:"Maximum self-consumption",nl:"Maximaal eigen verbruik"},balanced:{en:"Balanced",nl:"Gebalanceerd"},max_trading:{en:"Maximum market trading",nl:"Maximale markthandel"},cheap_charge_only:{en:"Cheap charging only",nl:"Alleen goedkoop inkopen"},manual:{en:"Fully manual",nl:"Volledig handmatig"},calendar_day:{en:"Per calendar day",nl:"Per kalenderdag"},rolling:{en:"Rolling 24 hours",nl:"Voortschrijdend 24 uur"},provider:{en:"Provider price (all-in)",nl:"Prijs van provider (all-in)"},formula:{en:"Formula",nl:"Formule"},provider_return:{en:"Provider feed-in price",nl:"Terugleverprijs van provider"},same_as_buy:{en:"Same as buy price (netting)",nl:"Gelijk aan inkoopprijs (saldering)"},consumer_excl_tax:{en:"Consumer price excl. energy tax",nl:"Consumentenprijs excl. energiebelasting"},market:{en:"Bare market price",nl:"Kale marktprijs"}},dt=[h("strategy","strategy","select",["Strategy","Strategie"],["How charging and selling are balanced against own consumption.","Hoe laden en verkopen worden afgewogen tegen eigen verbruik."],{options:["max_self_consumption","balanced","max_trading","cheap_charge_only","manual"]}),h("horizon","strategy","select",["Planning horizon","Planningshorizon"],["Quarter budgets per calendar day, or over the next 24 hours.","Kwartierbudgetten per kalenderdag, of over de komende 24 uur."],{options:["calendar_day","rolling"]}),h("charge_quarters","strategy","number",["Charge quarters","Laadkwartieren"],["Number of cheapest quarters selected for charging (max. charge duration).","Aantal goedkoopste kwartieren voor laden (max. laadduur)."],{min:0,max:96,step:1}),h("sell_quarters","strategy","number",["Sell quarters","Verkoopkwartieren"],["Number of most expensive quarters selected for selling (max. sell duration).","Aantal duurste kwartieren voor verkopen (max. verkoopduur)."],{min:0,max:96,step:1}),h("absolute_charge_price","strategy","number",["Absolute cheap charge price","Absolute goedkope laadprijs"],["At or below this buy price charging is allowed in any quarter (SoC limits still apply).","Op of onder deze inkoopprijs mag in ieder kwartier geladen worden (SoC-grenzen blijven gelden)."],{unit:"\u20AC/kWh",min:-1,max:1,step:.001}),h("min_margin","strategy","number",["Minimum margin","Minimale marge"],["Sell \u2212 buy / efficiency \u2212 wear must be at least this.","Verkoop \u2212 inkoop / rendement \u2212 slijtage moet minstens dit zijn."],{unit:"\u20AC/kWh",min:0,max:1,step:.001}),h("round_trip_efficiency","strategy","percent",["Round-trip efficiency","Round-trip-rendement"],["Energy out / energy in of the battery system.","Energie uit / energie in van het accusysteem."],{unit:"%",min:50,max:100,step:1}),h("battery_wear_cost","strategy","number",["Battery wear cost","Accuslijtagekosten"],["Cost per kWh cycled, deducted from every margin.","Kosten per gecyclede kWh, afgetrokken van iedere marge."],{unit:"\u20AC/kWh",min:0,max:.5,step:.001}),h("auto_charge","strategy","boolean",["Automatic charging","Automatisch laden"],["Allow planned and cheap-price charging.","Sta geplande en goedkope laadacties toe."]),h("auto_sell","strategy","boolean",["Automatic selling","Automatisch verkopen"],["Allow planned selling. Cheap charging keeps working when off.","Sta gepland verkopen toe. Goedkoop laden blijft werken als dit uit staat."]),h("max_charge_soc","battery","number",["Maximum charge SoC","Maximale laad-SoC"],["Automatic and forced charging stop here.","Automatisch en geforceerd laden stoppen hier."],{unit:"%",min:0,max:100,step:1}),h("restart_charge_soc","battery","number",["Restart charging below","Herstart laden onder"],["A new charge action only starts below this SoC.","Een nieuwe laadactie start alleen onder deze SoC."],{unit:"%",min:0,max:100,step:1}),h("min_sell_soc","battery","number",["Minimum sell SoC","Minimale verkoop-SoC"],["Selling stops here (energy reserve for own use).","Verkopen stopt hier (energiereserve voor eigen gebruik)."],{unit:"%",min:0,max:100,step:1}),h("restart_sell_soc","battery","number",["Restart selling from","Herstart verkopen vanaf"],["A new sell action only starts at or above this SoC.","Een nieuwe verkoopactie start pas vanaf deze SoC."],{unit:"%",min:0,max:100,step:1}),h("battery_min_temp_c","battery","number",["Minimum battery temperature","Minimale accutemperatuur"],["Trading is blocked below (needs temperature sensor).","Handel wordt eronder geblokkeerd (vereist temperatuursensor)."],{unit:"\xB0C",min:-30,max:30,step:1}),h("battery_max_temp_c","battery","number",["Maximum battery temperature","Maximale accutemperatuur"],["Trading is blocked above.","Handel wordt erboven geblokkeerd."],{unit:"\xB0C",min:20,max:80,step:1}),h("normal_setpoint_w","power","number",["Normal grid setpoint","Normaal gridsetpoint"],["Setpoint for normal ESS operation (negative = slight export).","Setpoint voor normaal ESS-bedrijf (negatief = lichte teruglevering)."],{unit:"W",min:-1e4,max:1e4,step:10}),h("charge_power_w","power","number",["Charge setpoint","Laadsetpoint"],["Grid import target while charging. Not the battery power.","Netimportdoel tijdens laden. Niet het accuvermogen."],{unit:"W",min:0,max:5e4,step:100}),h("sell_power_w","power","number",["Sell power","Verkoopvermogen"],["Grid export target while selling.","Netexportdoel tijdens verkopen."],{unit:"W",min:0,max:5e4,step:100}),h("force_max_minutes","power","number",["Max. forced action duration","Max. duur geforceerde actie"],["Forced charge/sell stops automatically after this time.","Geforceerd laden/verkopen stopt automatisch na deze tijd."],{unit:"min",min:5,max:1440,step:5}),h("tariff.buy_model","prices","select",["Buy price model","Inkoopprijsmodel"],["All-in price from the provider, or a formula from the market price.","All-in prijs van de provider, of een formule op de marktprijs."],{options:["provider","formula"]}),h("tariff.sell_model","prices","select",["Sell price model","Terugleverprijsmodel"],["Used when netting is not active. Zonneplan: 'provider feed-in price' uses the integration's return_price.","Gebruikt als saldering niet actief is. Zonneplan: 'terugleverprijs van provider' gebruikt de return_price van de integratie."],{options:["provider_return","consumer_excl_tax","same_as_buy","formula","market"]}),h("tariff.netting_enabled","prices","boolean",["Netting (salderingsregeling)","Salderingsregeling"],["While active the sell price equals the buy price.","Zolang actief is de terugleverprijs gelijk aan de inkoopprijs."]),h("tariff.netting_end","prices","text",["Netting ends on","Saldering eindigt op"],["First day without netting (NL: 2027-01-01).","Eerste dag zonder saldering (NL: 2027-01-01)."]),h("tariff.vat_rate","prices","percent",["VAT","Btw"],["VAT rate used in formulas.","Btw-tarief in formules."],{unit:"%",min:0,max:50,step:1}),h("tariff.energy_tax","prices","number",["Energy tax (excl. VAT)","Energiebelasting (excl. btw)"],["Used by the buy formula only. Enter the current rate yourself.","Alleen voor de inkoopformule. Vul zelf het actuele tarief in."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),h("tariff.buy_markup","prices","number",["Supplier markup buy (excl. VAT)","Leveranciersopslag inkoop (excl. btw)"],["Added to the market price in the buy formula.","Opgeteld bij de marktprijs in de inkoopformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),h("tariff.sell_markup","prices","number",["Markup sell (excl. VAT)","Opslag teruglevering (excl. btw)"],["Added to the market price in the sell formula.","Opgeteld bij de marktprijs in de terugleverformule."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),h("tariff.sell_vat","prices","boolean",["VAT on feed-in","Btw over teruglevering"],["Apply VAT in the sell formula.","Btw toepassen in de terugleverformule."]),h("tariff.sell_bonus_factor","prices","number",["Feed-in bonus factor","Terugleverbonusfactor"],["Multiplier for positive feed-in prices (e.g. 1.1).","Vermenigvuldiger voor positieve terugleverprijzen (bijv. 1,1)."],{min:.5,max:2,step:.01}),h("tariff.sell_fee","prices","number",["Feed-in costs","Terugleverkosten"],["Deducted from every sell price.","Afgetrokken van iedere terugleverprijs."],{unit:"\u20AC/kWh",min:0,max:1,step:1e-4}),h("tariff.battery_tax_correction","prices","number",["Battery tax correction","Belastingcorrectie thuisbatterij"],["Reserved for future storage tax rules; deducted from sell prices.","Gereserveerd voor toekomstige belastingregels; afgetrokken van terugleverprijzen."],{unit:"\u20AC/kWh",min:-1,max:1,step:1e-4}),h("dess_check","advanced","boolean",["DESS conflict check","DESS-conflictcontrole"],["Never control while Victron Dynamic ESS is active.","Nooit aansturen zolang Victron Dynamic ESS actief is."]),h("max_sensor_age_s","advanced","number",["Maximum sensor age","Maximale leeftijd sensorgegevens"],["Older SoC readings block control (watchdog).","Oudere SoC-metingen blokkeren de aansturing (watchdog)."],{unit:"s",min:30,max:3600,step:10}),h("refresh_interval_s","advanced","number",["RAM setpoint refresh","RAM-setpoint verversen"],["How often an active temporary setpoint is rewritten.","Hoe vaak een actief tijdelijk setpoint opnieuw geschreven wordt."],{unit:"s",min:5,max:120,step:1}),h("setpoint_deadband_w","advanced","number",["Setpoint deadband","Setpoint-dode zone"],["Smaller changes are not written (prevents oscillation).","Kleinere wijzigingen worden niet geschreven (voorkomt oscillatie)."],{unit:"W",min:0,max:1e3,step:10}),h("readback_tolerance_w","advanced","number",["Feedback tolerance","Tolerantie terugmelding"],["Allowed difference between written and reported setpoint.","Toegestaan verschil tussen geschreven en teruggemeld setpoint."],{unit:"W",min:10,max:2e3,step:10}),h("max_write_failures","advanced","number",["Failures before blocking","Fouten voor blokkade"],["Consecutive write/feedback failures that stop active control.","Opeenvolgende schrijf-/terugmeldfouten die actieve aansturing stoppen."],{min:1,max:20,step:1}),h("notify_target","notifications","text",["Notification target","Notificatiedoel"],["A notify entity (notify.xxx) or notify service name (e.g. mobile_app_phone).","Een notify-entiteit (notify.xxx) of notify-dienstnaam (bijv. mobile_app_telefoon)."])],pt=[{key:"charge_start",en:"Charging started",nl:"Laden gestart"},{key:"charge_stop",en:"Charging stopped",nl:"Laden gestopt"},{key:"sell_start",en:"Selling started",nl:"Verkopen gestart"},{key:"sell_stop",en:"Selling stopped",nl:"Verkopen gestopt"},{key:"negative_price",en:"Negative prices",nl:"Negatieve prijzen"},{key:"max_soc_reached",en:"Maximum SoC reached",nl:"Maximale SoC bereikt"},{key:"min_sell_soc_reached",en:"Minimum sell SoC reached",nl:"Minimale verkoop-SoC bereikt"},{key:"sensor_unavailable",en:"Sensors unavailable",nl:"Sensoren onbeschikbaar"},{key:"communication_error",en:"Communication errors",nl:"Communicatiestoringen"},{key:"action_blocked",en:"Blocked actions",nl:"Geblokkeerde acties"},{key:"safety_issue",en:"Safety issues",nl:"Veiligheidsproblemen"},{key:"recovered",en:"Recovery after a fault",nl:"Herstel na storing"}];function J(s,t){return t.split(".").reduce((e,i)=>e?e[i]:void 0,s)}function ut(s,t){let e=t;return(s.type==="number"||s.type==="percent")&&(e=Number(t),s.type==="percent"&&(e=e/100),s.step!==void 0&&Number.isInteger(s.step)&&s.type==="number"&&(e=Math.round(e))),s.key.startsWith("tariff.")?{tariff:{[s.key.slice(7)]:e}}:{[s.key]:e}}var le="2026.12.06";var Lt=["overview","planning","settings","history","diagnostics"],ht="victron_smart_ess",Q=class extends ${constructor(){super(...arguments);this._tab="overview";this._day="today";this._selected=null;this._error=null;this._message=null;this._period="day";this._width=0}static getConfigElement(){return document.createElement("victron-smart-ess-card-editor")}static getStubConfig(){return{type:"custom:victron-smart-ess-card",view:"full"}}setConfig(e){if(!e)throw new Error("Invalid configuration");this._config={view:"full",...e},this._config.view&&this._config.view!=="full"&&(this._tab=this._config.view),this._resubscribe()}getCardSize(){return this._config?.view==="overview"?5:8}getGridOptions(){return{columns:12,min_columns:6,rows:"auto"}}get uiLang(){return oe(this.hass?.locale?.language??this.hass?.language)}get loc(){return Ke(this.hass?.locale,this.uiLang,this._data?.time_zone??"UTC")}tr(e){return j(this.uiLang,e)}connectedCallback(){super.connectedCallback(),this._resubscribe(),typeof ResizeObserver<"u"&&(this._resize??=new ResizeObserver(e=>{let i=Math.round(e[0]?.contentRect.width??0);Math.abs(i-this._width)>=4&&(this._width=i)}),this._resize.observe(this))}disconnectedCallback(){super.disconnectedCallback(),this._unsubscribe(),this._resize?.disconnect()}_basis(e){if(!e)return"\u2013";let i=`basis.${e}`,r=this.tr(i);return r!==i?r:Te[e]?.[this.uiLang]??e}_sellNote(e){let i=!!J(e.settings,"tariff.netting_enabled"),r=String(J(e.settings,"tariff.netting_end")??""),n=this._basis(String(J(e.settings,"tariff.sell_model")??"")),a=e.plan?.days?.[0]?.date??"";return i&&r&&(!a||a<r)?this.tr("note.netting").replaceAll("{date}",nt(r,this.loc)).replace("{model}",n):this.tr("note.sell_model").replace("{model}",this._basis(e.prices?.sell_basis??null))}updated(e){e.has("hass")&&this.hass&&!this._unsub&&this._resubscribe()}_unsubscribe(){this._unsub&&(this._unsub.then(e=>e()).catch(()=>{}),this._unsub=void 0)}_resubscribe(){!this.hass||!this._config||!this.isConnected||this._unsub&&this._subscribedEntry===(this._config.entry_id??"")||(this._unsubscribe(),this._subscribedEntry=this._config.entry_id??"",this._unsub=this.hass.connection.subscribeMessage(e=>{this._data=e,this._error=null},{type:`${ht}/subscribe`,entry_id:this._config.entry_id||null}),this._unsub.catch(e=>{this._error=e?.message??this.tr("not_loaded"),this._unsub=void 0}))}async _ws(e,i={}){if(!this.hass||!this._data)return!1;try{return await this.hass.callWS({type:`${ht}/${e}`,entry_id:this._data.entry_id,...i}),this._message=this.tr("saved"),setTimeout(()=>this._message=null,2500),!0}catch(r){let n=String(r?.message??r).split(",").map(a=>k(this.uiLang,a.trim())).join(", ");return this._message=`\u26A0 ${n}`,!1}}render(){let e=this._config?.view??"full",i=this._data,r=this._config?.title??i?.title??"Victron Smart ESS";return this._error&&!i?d`<ha-card><div class="pad muted">${this._error}</div></ha-card>`:i?d`
      <ha-card>
        <div class="header">
          <div class="title">${r}</div>
          ${i.settings.simulation?d`<span class="badge sim">${this.tr("simulation")}</span>`:u}
        </div>
        ${e==="full"?d`<div class="tabs" role="tablist">
              ${Lt.map(n=>d`<button role="tab" aria-selected=${this._tab===n} class=${this._tab===n?"active":""} @click=${()=>this._tab=n}>
                  ${this.tr(`tab.${n}`)}
                </button>`)}
            </div>`:u}
        <div class="body">${this._renderTab(i)}</div>
        ${this._message?d`<div class="toast">${this._message}</div>`:u}
      </ha-card>
    `:d`<ha-card><div class="pad muted">${this.tr("loading")}</div></ha-card>`}_renderTab(e){switch(this._tab){case"planning":return this._renderPlanning(e);case"settings":return this._renderSettings(e);case"history":return this._renderHistory(e);case"diagnostics":return this._renderDiagnostics(e);default:return this._renderOverview(e)}}_metric(e,i,r=""){return d`<div class="metric ${r}"><span class="label">${e}</span><span class="value">${i}</span></div>`}_renderOverview(e){let i=e.readings??{},r=e.decision,n=this.uiLang,a=i.soc,l=e.settings,o=!(e.safety?.issues??[]).some(v=>["setpoint_entity_unavailable","write_failures","readback_mismatch","soc_stale"].includes(v.code)),c=Xe(e,this.loc,v=>this.tr(v)),p=e.plan?.days?.[0]?.expected_margin_eur,g=!!this.hass?.user?.is_admin,m=e.safety?.status??"ok",_=d`<span class="muted">–</span>`;return d`
      <div class="status ${r?.action??"idle"}">
        <div class="status-main">
          <span class="dot"></span>
          <span class="status-action">${this.tr(`action.${r?.action??"none"}`)}</span>
          <span class="muted">· ${this.tr(`mode.${l.control_mode}`)}</span>
        </div>
        <div class="status-reason">${r?k(n,r.reason):"\u2013"}</div>
        <div class="status-sub muted">
          ${this.tr("label.controller")}: ${this.tr(`controller.${r?.controller??"victron_ess"}`)} ·
          ${this.tr("label.setpoint")}: ${y(r?.setpoint_w??null,this.loc)}
          ${r?.blocked?.length?d` · ⚠ ${r.blocked.map(v=>k(n,v)).join(", ")}`:u}
        </div>
      </div>

      <div class="soc">
        <div class="soc-head">
          <span>${this.tr("label.soc")} <b class="soc-pct">${T(a,0,"%",this.loc)}</b></span>
          <span class="muted">${T(i.available_kwh,1,"",this.loc)} ${this.tr("label.of")} ${T(i.capacity_kwh,1,"kWh",this.loc)}</span>
        </div>
        <div class="bar"><div class="fill" style="width:${a??0}%"></div>
          <div class="mark" style="left:${l.min_sell_soc}%" title="min sell"></div>
          <div class="mark" style="left:${l.restart_charge_soc}%" title="restart"></div>
          <div class="mark max" style="left:${l.max_charge_soc}%" title="max"></div>
        </div>
        ${(i.soc_individual??[]).length?d`<div class="individual">${this.tr("label.individual")}:
              ${i.soc_individual.map((v,M)=>d`<span class="chip">#${M+1} ${T(v,0,"%",this.loc)}</span>`)}</div>`:u}
      </div>

      <section>
        <h3>${this.tr("section.now")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.battery_power"),y(i.battery_power_w,this.loc))}
          ${this._metric(this.tr("label.grid_power"),y(i.grid_power_w,this.loc))}
          ${this._metric(this.tr("label.pv_power"),y(i.pv_power_w,this.loc))}
          ${i.ev_power_w!==null&&i.ev_power_w!==void 0?this._metric(this.tr("label.ev_power"),y(i.ev_power_w,this.loc)):u}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.prices")}</h3>
        <div class="grid flow">
          ${this._metric(this.tr("label.buy"),x(e.prices?.current_buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(e.prices?.current_sell,this.loc))}
          ${this._metric(this.tr("label.next_charge"),e.next_charge?ke(e.next_charge.start,this.loc):_,"charge")}
          ${this._metric(this.tr("label.next_sell"),e.next_sell?ke(e.next_sell.start,this.loc):_,"sell")}
        </div>
        <div class="row-line">
          <span class="muted">${this.tr("label.margin")}</span>
          <b>${ae(p,this.loc)}</b>
        </div>
      </section>

      <section>
        <h3>${this.tr("section.system")}</h3>
        <div class="chips">
          <span class="state ${m==="ok"?"good":m==="warning"?"warn":"bad"}">
            ${this.tr("label.safety")}: ${this.tr(`status.${m}`)}</span>
          <span class="state ${o?"good":"bad"}">
            ${this.tr("label.communication")}: ${o?this.tr("comm.ok"):this.tr("comm.problem")}</span>
        </div>
        <div class="limits">
          ${c.length?c.map(([v,M])=>d`<div class="row-line"><span class="muted">${v}</span><span>${M}</span></div>`):d`<div class="muted small">${this.tr("limit.none")}</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("section.control")}</h3>
        <div class="modebar" role="radiogroup">
          ${["auto","normal_ess","force_charge","force_sell","off"].map(v=>d`<button role="radio" aria-checked=${l.control_mode===v} class=${l.control_mode===v?"active":""}
              @click=${()=>this._ws("set_mode",{mode:v})}>${this.tr(`mode.${v}`)}</button>`)}
        </div>
        <div class="switches">
          ${["market_trading","auto_charge","auto_sell","simulation"].map(v=>d`<label class="switch-row">
              <span>${this.tr(`control.${v}`)}</span>
              <input type="checkbox" class="switch" role="switch" .checked=${!!l[v]} ?disabled=${!g}
                @change=${M=>this._ws("update_settings",{changes:{[v]:M.target.checked}})} />
            </label>`)}
        </div>
      </section>
    `}_visibleSlots(e){let i=e.plan?.slots??[];if(this._day==="both"||!i.length)return i;let r=e.plan?.days?.[0]?.date;return i.filter(n=>Qe(n.start,e.time_zone)===r==(this._day==="today"))}_renderPlanning(e){let i=this.uiLang,r=e.plan;if(!r||!r.slots.length)return d`<div class="muted pad">${this.tr("no_prices")}</div>`;let n=this._visibleSlots(e),a=this._day==="tomorrow"?1:0,l=this._day==="both"?null:r.days[a],o=r.slots.find(p=>W(p.start)===this._selected)??null,c=this._sellNote(e);return d`
      <div class="segmented">
        ${["today","tomorrow","both"].map(p=>d`<button class=${this._day===p?"active":""} @click=${()=>this._day=p}>${this.tr(`label.${p}`)}</button>`)}
      </div>
      ${r.tomorrow_available?u:d`<div class="note">${this.tr("tomorrow_unavailable")}</div>`}
      ${c?d`<div class="note info">${c}</div>`:u}
      ${n.length?d`<div class="chart-wrap">
            ${ot({slots:n,now:e.now,threshold:e.settings.absolute_charge_price??null,selected:this._selected,executed:e.executed??{},socForecast:r.soc_forecast,loc:this.loc,width:Math.max((this._width||400)-32,240),onSelect:p=>this._selected=W(p.start)})}
          </div>
          <div class="legend">
            ${["charge","sell","idle","blocked","rejected"].map(p=>d`<span><i class="sw ${p}"></i>${this.tr(`legend.${p}`)}</span>`)}
            <span><i class="ln sell"></i>${this.tr("legend.sell_price")}</span>
            <span><i class="ln thr"></i>${this.tr("label.threshold")}</span>
            ${r.soc_forecast?d`<span><i class="ln soc"></i>${this.tr("label.forecast")}</span>`:u}
            <span><i class="sw exec"></i>${this.tr("label.executed")}</span>
          </div>`:d`<div class="muted pad">${this.tr("tomorrow_unavailable")}</div>`}
      ${o?this._renderSlotDetail(e,o):u}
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
              ${this._metric(this.tr("label.margin_plan"),ae(l.expected_margin_eur,this.loc))}
            </div>
          </section>`:u}
      ${r.notes.filter(p=>p!=="tomorrow_prices_unavailable").map(p=>d`<div class="note">${k(i,p)}</div>`)}
    `}_renderSlotDetail(e,i){let r=this.uiLang,n=W(i.start),a=e.executed?.[n];return d`
      <div class="detail">
        <div class="detail-head">
          <b>${xe(i.start,this.loc)}–${xe(i.end,this.loc)}</b>
          <span class="pill ${i.action}">${this.tr("label.planned")}: ${this.tr(`action.${i.action}`)}</span>
          ${a?d`<span class="pill ${a}">${this.tr("label.executed")}: ${this.tr(`action.${a}`)}</span>`:u}
        </div>
        <div class="grid">
          ${this._metric(this.tr("label.buy"),x(i.buy,this.loc))}
          ${this._metric(this.tr("label.sell"),x(i.sell,this.loc))}
          ${this._metric(this.tr("label.power"),y(i.power_w,this.loc))}
          ${this._metric(this.tr("label.margin_kwh"),i.margin===null?"\u2013":x(i.margin,this.loc))}
        </div>
        ${i.reasons.length?d`<div><span class="muted">${this.tr("label.why")}:</span> ${i.reasons.map(l=>k(r,l)).join(", ")}</div>`:u}
        ${i.rejected.length?d`<div class="warn"><span class="muted">${this.tr("label.blocked_by")}:</span> ${i.rejected.map(l=>k(r,l)).join(", ")}</div>`:u}
        ${!i.past&&this.hass?.user?.is_admin?d`<div class="override-row"><span class="muted">${this.tr("label.override")}:</span>
              ${["auto","charge","sell","idle","block"].map(l=>d`<button class=${(i.override??"auto")===l?"active":""} @click=${()=>this._ws("set_slot",{start:n,action:l})}>${this.tr(`override.${l}`)}</button>`)}</div>`:u}
      </div>
    `}_renderField(e,i){let r=this.uiLang,n=!!this.hass?.user?.is_admin,a=J(e.settings,i.key);i.type==="percent"&&typeof a=="number"&&(a=Math.round(a*1e3)/10);let l=c=>this._ws("update_settings",{changes:ut(i,c)}),o;return i.type==="boolean"?o=d`<input type="checkbox" class="switch" role="switch" .checked=${!!a} ?disabled=${!n} @change=${c=>l(c.target.checked)} />`:i.type==="select"?o=d`<select ?disabled=${!n} @change=${c=>l(c.target.value)}>
        ${(i.options??[]).map(c=>d`<option value=${c} ?selected=${c===a}>${Te[c]?.[r]??c}</option>`)}
      </select>`:i.type==="text"?o=d`<input type="text" .value=${a??""} ?disabled=${!n} @change=${c=>l(c.target.value)} />`:o=d`<span class="num"><input type="number" .value=${String(a??"")} min=${i.min??""} max=${i.max??""} step=${i.step??"any"} ?disabled=${!n}
          @change=${c=>l(c.target.value)} />${i.unit?d`<span class="unit">${i.unit}</span>`:u}</span>`,d`<div class="field"><div class="flabel">${i.label[r]}</div><div class="finput">${o}</div><div class="fhelp">${i.help[r]}</div></div>`}_renderSettings(e){let i=this.uiLang,r=!!this.hass?.user?.is_admin,n=["strategy","battery","power","prices","advanced","notifications"],a=e.settings.charge_power_tiers??[],l=e.settings.blocked_windows??[];return d`
      ${r?u:d`<div class="note">${this.tr("admin_only")}</div>`}
      ${n.map(o=>d`<details class="group" ?open=${o==="strategy"}>
          <summary>${this.tr(`group.${o}`)}</summary>
          ${dt.filter(c=>c.group===o).map(c=>this._renderField(e,c))}
          ${o==="power"?this._renderTiers(a,r):u}
          ${o==="strategy"?this._renderWindows(l,r):u}
          ${o==="notifications"?pt.map(c=>d`<label class="switch-row"><span>${c[i]}</span><input type="checkbox" class="switch" role="switch" .checked=${!!e.settings.notify_events?.[c.key]} ?disabled=${!r}
                  @change=${p=>this._ws("update_settings",{changes:{notify_events:{...e.settings.notify_events,[c.key]:p.target.checked}}})} /></label>`):u}
        </details>`)}
      ${r?d`<div class="actions">
            <button @click=${()=>this._ws("reset_settings")}>${this.tr("reset")}</button>
            <button @click=${()=>this._ws("clear_overrides")}>${this.tr("clear_overrides")}</button>
          </div>`:u}
    `}_renderTiers(e,i){let r=this.uiLang,n=a=>this._ws("update_settings",{changes:{charge_power_tiers:a}});return d`<div class="field col">
      <div class="flabel">${r==="nl"?"Laadsetpoint bij lage/negatieve prijzen":"Charge setpoint at low/negative prices"}</div>
      <div class="fhelp">${r==="nl"?"Bij een prijs op of onder de grens wordt dit setpoint gebruikt (begrensd door installatielimieten).":"At or below the price, this setpoint is used (clamped to installation limits)."}</div>
      ${e.map((a,l)=>d`<div class="tier">
          ≤ <input type="number" step="0.01" .value=${String(a.max_price)} ?disabled=${!i}
            @change=${o=>n(e.map((c,p)=>p===l?{...c,max_price:Number(o.target.value)}:c))} /> €/kWh →
          <input type="number" step="100" .value=${String(a.power_w)} ?disabled=${!i}
            @change=${o=>n(e.map((c,p)=>p===l?{...c,power_w:Math.round(Number(o.target.value))}:c))} /> W
          ${i?d`<button class="icon" @click=${()=>n(e.filter((o,c)=>c!==l))}>✕</button>`:u}
        </div>`)}
      ${i?d`<button class="small" @click=${()=>n([...e,{max_price:-.2,power_w:e[e.length-1]?.power_w??8e3}])}>+</button>`:u}
    </div>`}_renderWindows(e,i){let r=this.uiLang,n=l=>this._ws("update_settings",{changes:{blocked_windows:l}}),a=(l,o,c)=>n(e.map((p,g)=>g===l?{...p,[o]:c}:p));return d`<div class="field col">
      <div class="flabel">${r==="nl"?"Geblokkeerde tijdvakken (dagelijks)":"Blocked time windows (daily)"}</div>
      ${e.map((l,o)=>d`<div class="tier">
          <input type="time" .value=${l.start} ?disabled=${!i} @change=${c=>a(o,"start",c.target.value)} /> –
          <input type="time" .value=${l.end} ?disabled=${!i} @change=${c=>a(o,"end",c.target.value)} />
          <select ?disabled=${!i} @change=${c=>a(o,"action",c.target.value)}>
            ${["all","charge","sell"].map(c=>d`<option value=${c} ?selected=${l.action===c}>${c==="all"?r==="nl"?"alles":"all":this.tr(`legend.${c}`)}</option>`)}
          </select>
          ${i?d`<button class="icon" @click=${()=>n(e.filter((c,p)=>p!==o))}>✕</button>`:u}
        </div>`)}
      ${i?d`<button class="small" @click=${()=>n([...e,{start:"17:00",end:"20:00",action:"charge"}])}>+</button>`:u}
    </div>`}_renderHistory(e){let i=it(e.history?.days??{},this._period).slice(-14).reverse(),r=e.limits.battery_capacity_kwh||0,n=[{key:"grid_import_kwh",label:"hist.import",unit:"kWh",digits:1,kind:"measured"},{key:"grid_export_kwh",label:"hist.export",unit:"kWh",digits:1,kind:"measured"},{key:"battery_charged_kwh",label:"hist.charged",unit:"kWh",digits:1,kind:"measured"},{key:"battery_discharged_kwh",label:"hist.discharged",unit:"kWh",digits:1,kind:"measured"},{key:"import_cost_eur",label:"hist.cost",unit:"\u20AC",digits:2,kind:"calc"},{key:"export_revenue_eur",label:"hist.revenue",unit:"\u20AC",digits:2,kind:"calc"}],a=i[0],l=o=>r?T((o.battery_discharged_kwh??0)/r,2,"",this.loc):"\u2013";return d`
      <div class="segmented">
        ${["day","week","month","year"].map(o=>d`<button class=${this._period===o?"active":""} @click=${()=>this._period=o}>${this.tr(`period.${o}`)}</button>`)}
      </div>
      ${i.length?d`<section>
              <h3>${Ae(a.key,this._period,this.loc)}</h3>
              <div class="grid flow">
                ${n.map(o=>this._metric(`${this.tr(o.label)}`,o.unit==="\u20AC"?ae(a.values[o.key]??0,this.loc):T(a.values[o.key]??0,o.digits,o.unit,this.loc),o.kind))}
                ${this._metric(this.tr("hist.cycles"),l(a.values),"calc")}
              </div>
            </section>
            <div class="table-wrap"><table class="history">
              <thead>
                <tr><th class="sticky">${this.tr("hist.period")}</th>
                  ${n.map(o=>d`<th class=${o.kind}>${this.tr(o.label)}<span class="unit">${o.unit}</span></th>`)}
                  <th class="calc">${this.tr("hist.cycles")}</th></tr>
              </thead>
              <tbody>
                ${i.map(o=>d`<tr><td class="sticky">${Ae(o.key,this._period,this.loc)}</td>
                    ${n.map(c=>d`<td>${T(o.values[c.key],c.digits,"",this.loc)}</td>`)}
                    <td>${l(o.values)}</td></tr>`)}
              </tbody></table></div>
            <div class="legend"><span><i class="sw measured"></i>${this.tr("history.measured")}</span><span><i class="sw calc"></i>${this.tr("history.calculated")}</span></div>`:d`<div class="muted pad">${this.tr("history.empty")}</div>`}
      <div class="note info">${this.tr("history.note")}</div>
    `}_row(e,i,r=""){return d`<div class="row-line ${r}"><span class="muted">${e}</span><span class="rv">${i}</span></div>`}_renderDiagnostics(e){let i=this.uiLang,r=e.actuator??{},n=e.decision,a=async()=>{await navigator.clipboard?.writeText(JSON.stringify(e,null,2)),this._message=this.tr("diag.copied")},l=e.safety?.issues??[],o=Number(r.write_failures??0),c=Number(r.readback_mismatches??0),p=r.last_error??e.last_error,g=m=>m.replaceAll("_"," ").replace(/^./,_=>_.toUpperCase());return d`
      <section>
        <h3>${this.tr("diag.actuator")}</h3>
        <div class="rows">
          ${this._row(this.tr("diag.version"),e.version===le?e.version:`${e.version} \xB7 ${this.tr("diag.card")} ${le}`)}
          ${this._row(this.tr("diag.method"),this.tr(`method.${e.control_method}`)===`method.${e.control_method}`?e.control_method:this.tr(`method.${e.control_method}`))}
          ${this._row(this.tr("diag.desired"),y(r.desired_w,this.loc))}
          ${this._row(this.tr("diag.written"),y(r.written_w,this.loc))}
          ${this._row(this.tr("diag.readback"),y(r.readback_w,this.loc))}
          ${this._row(this.tr("diag.failures"),String(o),o?"bad":"")}
          ${this._row(this.tr("diag.mismatches"),String(c),c?"bad":"")}
          ${this._row(this.tr("diag.dess"),e.readings?.dess_state??"\u2013")}
          ${this._row(this.tr("diag.last_error"),p??this.tr("diag.none"),p?"bad":"")}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.decision")}</h3>
        <div class="rows">
          ${n?d`${this._row(this.tr("diag.action"),this.tr(`action.${n.action}`))}
              ${this._row(this.tr("label.reason"),k(i,n.reason))}
              ${this._row(this.tr("label.controller"),this.tr(`controller.${n.controller}`))}
              ${this._row(this.tr("label.setpoint"),y(n.setpoint_w??null,this.loc))}`:d`<div class="muted">–</div>`}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.issues")}</h3>
        ${l.length?d`<div class="rows">${l.map(m=>d`<div class="row-line issue ${m.severity}"><span>${k(i,m.code)}${m.detail?d` <span class="muted">(${m.detail})</span>`:u}</span>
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
          ${(e.prices?.errors??[]).length?this._row("\u26A0",e.prices.errors.map(m=>k(i,m)).join(", "),"bad"):u}
        </div>
      </section>

      <section>
        <h3>${this.tr("diag.entities")}</h3>
        <div class="rows">
          ${e.entities.map(m=>d`<div class="entity ${m.available?"":"bad"}">
              <div class="ename"><span>${g(m.role)}</span><span class="mono muted">${m.entity_id}</span></div>
              <div class="evalue"><span>${m.state??"\u2013"}${m.available&&m.unit?` ${m.unit}`:""}</span><span class="muted small">${m.age_s===null?"\u2013":`${m.age_s} s`}</span></div>
            </div>`)}
        </div>
      </section>
      <div class="actions"><button @click=${a}>${this.tr("diag.copy")}</button></div>
      <div class="muted small">${this.tr("diag.download_hint")}</div>
    `}};Q.properties={hass:{attribute:!1},_config:{state:!0},_data:{state:!0},_tab:{state:!0},_day:{state:!0},_selected:{state:!0},_error:{state:!0},_message:{state:!0},_period:{state:!0},_width:{state:!0}},Q.styles=I`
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
    .chart { display: block; max-width: 100%; }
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
    .finput select { max-width: 190px; }
    .field.col { display: flex; flex-direction: column; align-items: stretch; gap: 6px; }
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
  `;customElements.get("victron-smart-ess-card")||customElements.define("victron-smart-ess-card",Q);window.customCards=window.customCards||[];window.customCards.some(s=>s.type==="victron-smart-ess-card")||window.customCards.push({type:"victron-smart-ess-card",name:"Victron Smart ESS",description:"Price-aware Victron ESS control: overview, planning, settings, history and diagnostics.",preview:!1,documentationURL:"https://github.com/NickBootOne/victron-smart-ess/blob/main/docs/dashboard.md"});console.info(`%c VICTRON-SMART-ESS-CARD %c ${le} `,"background:#2e7d32;color:#fff","");export{Q as VictronSmartEssCard};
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
