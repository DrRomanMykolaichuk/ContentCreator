// Fixed narrated fixture. Keep the two language tracks, visual cuts and transcript in sync.
function audioLecture({media,t,s,head,esc,root,submit,complete,note}){
 const narration=[
  t('Потрібна якість не нижче вісімдесяти чотирьох балів. Спочатку відкиньмо моделі, які перевищують ліміт часу.','We need quality of at least eighty-four. At either deadline, first exclude models that take too long.'),
  t('За ліміту двісті дев’яносто дев’ять мілісекунд перемагає модель B. Модель D потребує триста мілісекунд, тож вона недопустима.','At two hundred ninety-nine milliseconds, model B wins. D takes three hundred milliseconds, so it is not eligible.'),
  t('За ліміту триста мілісекунд модель D стає допустимою і перемагає з дев’яноста двома балами. Змінився лише ліміт часу.','At three hundred milliseconds, D becomes eligible and wins with ninety-two points. Only the time cap changed.')
 ]
 const titles=[t('Правило відбору','Screening rule'),'299 '+t('мс','ms'),'300 '+t('мс','ms')]
 const times=[0,9,18], src=media?.audio?.[t(0,1)]
 const fixed=t('Записаний приклад: мінімум 84 бали, ліміти 299 і 300 мс.','Fixed recorded example: 84-point floor, caps of 299 and 300 ms.')
 const jump=i=>{
  const player=root.querySelector('#cc-audio')
  if(!player)return
  const seek=()=>{player.currentTime=times[i]}
  if(player.readyState)seek();else player.addEventListener('loadedmetadata',seek,{once:true})
 }
 const chapters=src?'<nav aria-label="'+t('Розділи аудіо','Audio chapters')+'"><div class="picks">'+titles.map((title,i)=>submit('audio-ch'+i,title,()=>jump(i),true,'secondary')).join('')+'</div></nav>':''
 return head(t('Аудіолекція','Audio lecture'),t('Прослухайте пояснення або прочитайте рівноцінний текст. Найважливіша відмінність: допустимість перед вибором.','Listen or read the equivalent transcript. The key distinction is eligibility before choice.'))+
  '<p class="muted">'+fixed+'</p>'+
  (src?'<audio id="cc-audio" controls preload="metadata" style="width:100%" src="'+esc(src)+'"></audio>':'')+chapters+
  '<section class="sheet" aria-label="'+t('Стенограма аудіо','Audio transcript')+'"><h3>'+t('Стенограма','Transcript')+'</h3><ol>'+narration.map((cue,i)=>'<li><strong>0:'+String(times[i]).padStart(2,'0')+' · '+titles[i]+'</strong><p>'+cue+'</p></li>').join('')+'</ol></section>'+
  (!s.done?submit('audio-finish',t('Завершити перегляд матеріалу','Finish reviewing'),()=>complete()):note(t('Завершення не оцінює знання.','Completion does not assess learning.')))
}
function videoLecture({media,t,s,head,esc,submit,complete,note}){
 const narration=[
  t('Потрібна якість не нижче вісімдесяти чотирьох балів. Спочатку відкиньмо моделі, які перевищують ліміт часу.','We need quality of at least eighty-four. At either deadline, first exclude models that take too long.'),
  t('За ліміту двісті дев’яносто дев’ять мілісекунд перемагає модель B. Модель D потребує триста мілісекунд, тож вона недопустима.','At two hundred ninety-nine milliseconds, model B wins. D takes three hundred milliseconds, so it is not eligible.'),
  t('За ліміту триста мілісекунд модель D стає допустимою і перемагає з дев’яноста двома балами. Змінився лише ліміт часу.','At three hundred milliseconds, D becomes eligible and wins with ninety-two points. Only the time cap changed.')
 ]
 const clock=['00:00:00.000','00:00:09.000','00:00:18.000','00:00:28.000']
 const captions='data:text/vtt;charset=utf-8,'+encodeURIComponent('WEBVTT\n\n'+narration.map((cue,i)=>clock[i]+' --> '+clock[i+1]+'\n'+cue).join('\n\n')+'\n')
 const src=media?.video?.[t(0,1)]
 const fixed=t('Записаний приклад: мінімум 84 бали, ліміти 299 і 300 мс.','Fixed recorded example: 84-point floor, caps of 299 and 300 ms.')
 return head(t('Відеолекція','Video lecture'),t('Подивіться один лінійний розбір із субтитрами. Ті самі числа й дії наведено у стенограмі.','Watch one linear worked example with captions. The transcript contains the same figures and decisions.'))+
  '<p class="muted">'+fixed+'</p>'+
  (src?'<figure><video id="cc-linear-video" controls playsinline preload="metadata" style="width:100%" src="'+esc(src)+'"><track kind="captions" label="'+t('Українська','English')+'" srclang="'+t('uk','en')+'" src="'+esc(captions)+'" default></video><figcaption>'+t('Межа часу змінюється, вимога до якості стала.','The time cap changes while the quality floor stays fixed.')+'</figcaption></figure>':'')+
  '<section class="sheet" aria-label="'+t('Стенограма відео','Video transcript')+'"><h3>'+t('Стенограма й опис кадрів','Transcript and frame descriptions')+'</h3><ol>'+narration.map((cue,i)=>'<li><strong>'+clock[i].slice(3,8)+'</strong><p>'+cue+'</p></li>').join('')+'</ol></section>'+
  (!s.done?submit('video-finish',t('Завершити перегляд матеріалу','Finish reviewing'),()=>complete()):note(t('Перегляд завершено без оцінки.','Review completed without a grade.')))
}
function interactiveVideo({media,t,s,head,esc,root,pick,submit,complete,draw,note}){
 const narration=[
  t('Потрібна якість не нижче вісімдесяти чотирьох балів. Спочатку відкиньмо моделі, які перевищують ліміт часу.','We need quality of at least eighty-four. At either deadline, first exclude models that take too long.'),
  t('За ліміту двісті дев’яносто дев’ять мілісекунд перемагає модель B. Модель D потребує триста мілісекунд, тож вона недопустима.','At two hundred ninety-nine milliseconds, model B wins. D takes three hundred milliseconds, so it is not eligible.'),
  t('За ліміту триста мілісекунд модель D стає допустимою і перемагає з дев’яноста двома балами. Змінився лише ліміт часу.','At three hundred milliseconds, D becomes eligible and wins with ninety-two points. Only the time cap changed.')
 ]
 const clock=['00:00:00.000','00:00:09.000','00:00:18.000','00:00:28.000']
 const src=media?.video?.[t(0,1)],gate=17.75
 const player=(reveal)=>{
  if(!src)return ''
  const rows=reveal?[2]:[0,1]
  const captions='data:text/vtt;charset=utf-8,'+encodeURIComponent('WEBVTT\n\n'+rows.map(i=>clock[i]+' --> '+clock[i+1]+'\n'+narration[i]).join('\n\n')+'\n')
  return '<video id="cc-interactive-video" playsinline preload="metadata" disablepictureinpicture style="width:100%" '+(reveal?'controls ':'tabindex="-1" ')+
   'src="'+esc(src+(reveal?'#t=18':'#t=0,'+gate))+'"><track kind="captions" label="'+t('Українська','English')+'" srclang="'+t('uk','en')+'" src="'+esc(captions)+'" default></video>'
 }
 const title=t('Інтерактивне відео','Interactive video')
 const fixed='<p class="muted">'+t('Самостійний приклад на фіксованих даних; він не змінюється з набором даних порталу.','Self-contained example with fixed data; it does not change with the portal dataset.')+'</p>'
 const goQuestion=()=>{if(!s.n&&!s.first){s.n=1;draw()}}
 if(!s.n&&!s.first){
  if(src)queueMicrotask(()=>{
   const p=root.querySelector('#cc-interactive-video')
   if(!p||p.controls||s.n||s.first)return
   const atGate=()=>{if(!p.isConnected||s.n||s.first)return;if(p.currentTime>=gate){p.pause();goQuestion()}}
   p.addEventListener('timeupdate',atGate);p.addEventListener('ended',goQuestion,{once:true})
   if(typeof p.requestVideoFrameCallback==='function'){
    const onFrame=(_,frame)=>{
     if(!p.isConnected||s.n||s.first)return
     if(frame.mediaTime>=gate){p.pause();goQuestion()}
     else p.requestVideoFrameCallback(onFrame)
    }
    p.requestVideoFrameCallback(onFrame)
   }
  })
  const play=()=>{const p=root.querySelector('#cc-interactive-video');if(p?.paused)p.play().catch(()=>goQuestion())}
  const pause=()=>root.querySelector('#cc-interactive-video')?.pause()
  return head(title,t('Відео зупиниться перед зміною ліміту: зробіть прогноз до розв’язку.','The video stops before the cap changes. Predict the result before the reveal.'))+fixed+player(false)+
   (src?'<div class="picks">'+submit('p4-play',t('Відтворити вступ','Play opening'),play)+submit('p4-pause',t('Пауза','Pause'),pause,true,'secondary')+'</div>':'')+
   submit('p4-text',t('Перейти до стенограми і прогнозу','Continue with transcript and prediction'),goQuestion,true,'secondary')
 }
 if(!s.first)return head(title,t('Зафіксуйте прогноз: яка модель переможе, якщо новий ліміт дорівнює 300 мс, а якість і далі не нижче 84?','Commit to a prediction: which model wins if the new cap is 300 ms and the quality floor remains 84?'))+fixed+
  '<section class="sheet" aria-label="'+t('Стенограма вступу','Opening transcript')+'"><p>'+narration[0]+'</p><p>'+narration[1]+'</p><p>'+t('Якість B — 84, D — 92. Інші моделі або гірші за B, або повільніші за 300 мс.','B scores 84, D scores 92. The other models either score below B or take more than 300 ms.')+'</p></section>'+
  pick('media-predict',[['B',t('B залишиться','B stays')],['D',t('D замінить B','D replaces B')],['none',t('Немає допустимої моделі','No feasible model')]],s.choice,k=>{s.choice=k;draw(false)})+
  submit('p4-reveal',t('Підтвердити прогноз','Commit prediction'),()=>{s.first=s.choice;s.n=2;draw()},!!s.choice)
 const onlyIfReplay=src&&s.n===3?player(true):''
 return head(title,t('Розбір і нова умова','Reveal and apply'))+fixed+
  note(t('Перший прогноз: ','First prediction: ')+(s.first==='none'?t('немає моделі','no model'):s.first)+'. '+narration[2])+
  (!s.done&&src&&s.n!==3?submit('p4-clip',t('Відкрити фінальний відеофрагмент','Open the final video segment'),()=>{s.n=3;draw()},true,'secondary'):'')+onlyIfReplay+
  (s.done?note(t('За ліміту 299 мс і мінімуму 92 немає допустимої моделі. Це формувальна перевірка без бала.','At 299 ms and a floor of 92, no model is feasible. This is an ungraded formative check.')):
   '<h3>'+t('Нова умова: ліміт 299 мс, мінімум 92 бали. Що оберете?','New condition: 299 ms cap and a 92-point floor. What do you choose?')+'</h3>'+
   pick('media-transfer',[['B','B'],['D','D'],['none',t('Немає допустимої моделі','No feasible model')]],s.transfer,k=>{s.transfer=k;if(k==='none'){s.n=2;complete()}else{s.retry=true;draw(false)}})+
   (s.retry?note(t('Перевірте обидві умови: B має лише 84 бали, а D не встигає.','Check both requirements: B has only 84 points, while D misses the deadline.'),true):''))
}
