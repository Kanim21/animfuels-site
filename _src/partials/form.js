  const form=document.getElementById('form'),done=document.getElementById('done'),sum=document.getElementById('sum');
  const to=form.dataset.to;
  const v=id=>document.getElementById(id).value.trim();
  const need=(id,err)=>{const ok=!!v(id);document.getElementById(err).hidden=ok;document.getElementById(id).setAttribute('aria-invalid',!ok);return ok};
  form.addEventListener('submit',e=>{
    e.preventDefault();
    const okName=need('f-name','e-name'),okEmail=need('f-email','e-email');
    if(!okName){document.getElementById('f-name').focus();return}
    if(!okEmail){document.getElementById('f-email').focus();return}
    const body=[...form.querySelectorAll('label')].map(l=>{const f=l.querySelector('input,select,textarea');return l.firstChild.textContent.trim()+': '+f.value.trim()}).join('\n');
    sum.textContent=body;
    done.classList.add('show');
    try{location.href='mailto:'+to+'?subject='+encodeURIComponent('Fuel pricing request')+'&body='+encodeURIComponent(body)}catch(err){}
  });
  document.getElementById('copy').addEventListener('click',async e=>{
    try{await navigator.clipboard.writeText(sum.textContent);e.target.textContent='Copied'}catch(err){e.target.textContent='Select the text above to copy'}
  });