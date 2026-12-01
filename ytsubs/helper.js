window.__log=window.__log||[];
if(!window.__patched){ window.__patched=true; const oc=HTMLInputElement.prototype.click; HTMLInputElement.prototype.click=function(){ if(this.type==='file' && window.__nextFile){ const dt=new DataTransfer(); dt.items.add(window.__nextFile); this.files=dt.files; window.__log.push('injected '+window.__nextFile.name); window.__nextFile=null; this.dispatchEvent(new Event('input',{bubbles:true})); this.dispatchEvent(new Event('change',{bubbles:true})); return; } if(this.type==='file'){ window.__log.push('blocked picker'); return; } return oc.apply(this,arguments); }; }
window.__vis=(sel,txt)=>[...document.querySelectorAll(sel)].filter(e=>e.offsetParent&&(!txt||e.textContent.trim()===txt));
window.__sleep=ms=>new Promise(r=>setTimeout(r,ms));
window.__wait=async(fn,ms=15000)=>{const t=Date.now();while(Date.now()-t<ms){const v=fn();if(v)return v;await __sleep(300);}return null;};
window.__load=async(name)=>{ const r=await fetch('https://raw.githubusercontent.com/metapetsworld/media/main/'+name+'?t='+Date.now()); if(!r.ok) throw new Error('fetch '+r.status+' '+name); const t=await r.text(); window.__nextFile=new File([t], name.split('/').pop(), {type:'application/x-subrip'}); return t.length; };
window.__own=async(file)=>{ const b=__vis('button','Subir manualmente').pop(); if(!b) return 'own: no button'; await __load(file); b.click(); const k=await __wait(()=>__vis('button','Continuar').pop()); if(!k) return 'own: no continue'; k.click(); const ok=await __wait(()=>/Se han subido los subt/.test(document.body.innerText)?1:null,15000); await __sleep(2500); return 'own: '+(ok?'uploaded':'no toast'); };
window.__add=async(label,file)=>{
 let row=[...document.querySelectorAll('ytgn-video-translation-row')].find(r=>r.innerText.trim().split('\n')[0].trim()===label);
 if(row){ row.querySelector('button').click(); }
 else { const a=__vis('button','Añadir idioma').pop(); if(!a) return label+': no add button'; a.click(); const it=await __wait(()=>__vis('tp-yt-paper-item',label)[0],6000); if(!it) return label+': no item'; it.click(); }
 const dlg=await __wait(()=>[...document.querySelectorAll('ytcp-dialog')].filter(e=>e.offsetParent&&e.innerText.includes('Subtítulos manuales')).pop());
 if(!dlg) return label+': no dialog';
 await __sleep(1000);
 let el=[...dlg.querySelectorAll('*')].filter(e=>e.children.length===0&&e.textContent.trim()==='Subtítulos manuales').pop(); let sr=el;
 while(sr&&sr!==dlg&&![...sr.querySelectorAll('button')].some(x=>x.offsetParent)) sr=sr.parentElement;
 if(!sr||sr===dlg) return label+': no subtitle row';
 const state=sr.innerText.replace(/\s+/g,' ').slice(0,80);
 const ab=[...sr.querySelectorAll('button')].filter(x=>x.offsetParent&&x.textContent.trim()==='Añadir')[0];
 if(!ab){ const x=[...dlg.querySelectorAll('button')].filter(b=>b.offsetParent&&/Cerrar|close/i.test(b.getAttribute('aria-label')||''))[0]; if(x) x.click(); await __sleep(800); return label+': already has ['+state+']'; }
 await __load(file); ab.click();
 const up=await __wait(()=>__vis('*','Subir archivo').pop()); if(!up) return label+': no upload option';
 up.click();
 const k=await __wait(()=>__vis('button','Continuar').pop()); if(!k) return label+': no continue'; k.click();
 const p=await __wait(()=>{const x=__vis('button','Publicar').pop(); return x&&x.getAttribute('aria-disabled')!=='true'&&!x.disabled?x:null;});
 if(!p) return label+': publish not enabled';
 await __sleep(1500); p.click();
 const ok=await __wait(()=>__vis('button','Publicar').length===0?1:null,15000);
 await __sleep(2500);
 return label+': '+(ok?'published':'editor still open');
};
'helper ok'
