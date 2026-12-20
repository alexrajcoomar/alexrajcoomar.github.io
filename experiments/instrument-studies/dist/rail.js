(() => {
const page=document.currentScript.dataset.page, base=page==='home'?'':'../', root=document.documentElement;
let theme='dark';
try{theme=localStorage.getItem('ar-theme')==='light'?'light':'dark'}catch{}
root.dataset.theme=theme;
const sv=(s,n=18,v=24)=>`<svg aria-hidden="true" width="${n}" viewBox="0 0 ${v} ${v}" stroke="currentColor" stroke-width="1.5" fill="none">${s}</svg>`;
const logo=sv('<circle cx="32" cy="32" r="28" opacity=".55"/><path d="M32 0v64M0 32h64" opacity=".5"/><path stroke-width="2.5" d="M11 55L32 6l21 49M19 37h24M32 18h10c11 0 11 17 0 17H32l19 20"/>',36,64);
const rep=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('');
const pages=[
['home','Sphere','Turn the portfolio and bring a hiring role into focus.',rep(5,i=>`<ellipse cx="32" cy="32" rx="${5+i*5.5}" ry="27" transform="rotate(30 32 32)"/>`)+'<ellipse cx="32" cy="32" rx="31" ry="7" transform="rotate(28 32 32)"/>'],
['atlas','Meridian','Zoom from the whole Atlas to one heading. Compare marks with words.',rep(5,i=>`<ellipse cx="32" cy="32" rx="${6+6*i}" ry="20"/>`)+'<path d="M2 32h60M6 22h52M6 42h52"/>'],
['passage','Passage','Unfold a document and follow one mark into the original text.',rep(7,i=>`<path d="M3 ${12+i*6.6}Q26 ${50-i*7} 40 ${14+i*6}h21"/>`)],
['proof','Threshold','Change the cut-off and reconstruct the Sino-Forest screen.',rep(22,i=>`<path transform="rotate(${i*8-84} 32 44)" d="M32 16v${i%3?5:10}"/>`)+'<path d="M4 44a28 28 0 0 1 56 0M32 44l14-19M4 49h56"/>'],
['echo','Resonance','Play a word across investigations and read where it occurs.',rep(6,i=>`<path d="M2 ${16+i*6}q14 0 20 ${-i*3}t16 ${i*3}t24 0"/>`)]
];
const link=k=>base+(k==='home'?'':k+'/')+'index.html';
const sun=sv('<circle cx="12" cy="12" r="4"/>'+rep(8,i=>`<path d="M12 1v4" transform="rotate(${i*45} 12 12)"/>`),21), moon=sv('<path d="M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z"/>',22);
document.currentScript.insertAdjacentHTML('beforebegin',`<header id="rail"><a class="ar-name" href="${link('home')}">${logo}Alex Rajcoomar</a><nav aria-label="Experiments">${pages.map(([k,t])=>`<a data-to="${k}" href="${link(k)}" ${k===page?'aria-current="page"':''}>${t}</a>`).join('')}</nav><div class="ar-tools"><button id="ar-theme"></button><button class="ar-grid" aria-haspopup="dialog">${sv('<path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z"/>')}Gallery</button></div></header><dialog id="gallery" aria-label="Experiment gallery"><div class="ar-title">Instrument studies<button aria-label="Close gallery">${sv('<path d="M4 4l16 16M4 20 20 4"/>')}</button></div>${pages.map(([k,t,d,s])=>`<a data-to="${k}" href="${link(k)}">${sv(s,54,64)}<strong>${t}</strong><small>${d}</small></a>`).join('')}<a class="ar-notes" href="${base}research.html">Studio notebook · Where to cut the world</a></dialog>`);
window.studioCarry=targets=>{
  for(const [key,url] of Object.entries(targets)){
    document.querySelectorAll('[data-to="'+key+'"]').forEach(a=>a.href=url||link(key))
  }
};
const toggle=document.getElementById('ar-theme'), gallery=document.getElementById('gallery');
function sync(){let light=root.dataset.theme==='light';toggle.innerHTML=light?moon:sun;toggle.title='Switch to '+(light?'Obsidian':'Archival Light');toggle.setAttribute('aria-label',toggle.title)}
toggle.onclick=()=>{root.dataset.theme=root.dataset.theme==='dark'?'light':'dark';sync();try{localStorage.setItem('ar-theme',root.dataset.theme)}catch{}window.dispatchEvent(new Event('studio-theme'))};sync();
document.querySelector('#rail .ar-grid').onclick=()=>gallery.showModal();
gallery.querySelector('button').onclick=()=>gallery.close();
gallery.onclick=e=>{if(e.target===gallery||e.target.closest('a'))gallery.close()};
})();
