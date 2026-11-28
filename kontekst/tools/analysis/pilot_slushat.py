#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Страница прослушивания пилота ремонта (шаг 1) — простым языком, для уха Laimis.
По каждому треку: оригинал и отдельные дорожки (стемы), лента «когда что звучит» (sloi.py), границы частей песни
(allin1; SongFormer — когда посчитан), манера голоса (manera_golosa.py по SwiftF0) и КОНКРЕТНЫЕ вопросы с таймкодами.

    python3 pilot_slushat.py      # → SLUSHAT.html

14.11.2026: переписано по замечанию Laimis — подписи были на жаргоне (UVR, demucs, allin1, «слой», «раздел»).
Открывать: SLUSHAT.html.
"""
import json, os
from urllib.parse import quote

BAZA = 'baza'; OUT = BAZA + '/_pilot/SLUSHAT.html'
KRUG = 3          # 1 — дорожки и голос (отвечены 14.11), 2 — части песни и Gemini (отвечены 15.11), 3 — разделение голосов (pilot-002)
# Третий круг: дорожки голоса из pilot-002 (baza/<трек>/pilot/razdel/*.mp3). Солист/хор, мужские/женские и эхо считаются
# из голоса новой модели (BS-Roformer 1297), поэтому в них только голос.
RAZDEL = [('golos_bs1297__vocals', 'голос — новая модель'), ('solist_hor__vocals', 'солист (ведущий голос)'),
          ('solist_hor__instrumental', 'хор / подпевка (без солиста)'), ('muzh_zhen__male', 'мужские голоса'),
          ('muzh_zhen__female', 'женские / высокие голоса'), ('bez_eha__noreverb', 'голос без эха'), ('bez_eha__reverb', 'только эхо')]
VOPROSY_KRUG3 = {
    '0664_the_swingle_singers_largo': ['«Солист»: слышна только солистка (Christiane Legrand), без остальных семи певцов? «Хор»: остальные без неё?',
                                       '«Мужские» и «женские»: правильно ли разошлись мужская и женская половины ансамбля?'],
    '0048_era_divano': ['«Хор» и «солист»: здесь, по вашей разметке, поёт хор, иногда эхом в 3–4 слоя (2:15–2:35). Что попало в «солиста» — первый слой хора?',
                        '«Женские» и «мужские»: в стаккато-частях (0:04–0:42, 1:10–1:48) вам казалось, что поёт женский хор. Что показывает разделение?'],
    '0006_robert_prizeman_stay_with_me': ['«Солист»: слышен один мальчик-солист отдельно от хора мальчиков? «Хор»: хор без солиста?'],
    '0468_janis_sprogis_pērļu_zvejnieks': ['«Солист»: только тенор (Sproģis)? «Хор»: только детский хор? Особенно 1:15–1:29 (поёт один хор) и 1:29–1:41 (хор и тенор).',
                                          '«Мужские» / «женские»: тенор ушёл в «мужские», детский хор — в «женские / высокие»?'],
    '0208_john_rutter_requiem_pie_jesu': ['«Солист»: только солистка (Elin Manahan Thomas), без хора? «Хор»: ответы хора 0:50–1:04 и 1:38–1:53 без неё?',
                                         '«Мужские» / «женские»: тенора и басы хора отдельно от сопрано? (по вашей разметке: «мальчишеский» = сопрано, «мужской» = тенора и басы)',
                                         '«Голос без эха»: голоса стали суше, а тихий хор не пропал? Сравните концовку 3:07–3:36.'],
    '1250_niagara_soleil_d_hiver': ['«Солист»: только певица? Есть ли отдельная подпевка в «хоре»?'],
    '0930_jane_weaver_i_need_a_connection': ['«Голос без эха» и «только эхо»: голос отделился от эха (вы слышите обработанный, «далёкий» голос)?'],
}
# Третий вопрос второго круга: что слушающая модель (Gemini) услышала на ОТДЕЛЬНОЙ дорожке — там, где это проверяемо и спорно
# (ответы — baza/<трек>/pilot/chto_v_dorozhke.json, 14.11.2026)
VOPROSY_DOROZHKI = {
    '0048_era_divano': ['Включите дорожку «всё остальное». Слушающая модель говорит: там соло аккордеона (баяна) на фоне синтезатора. Так?'],
    '0006_robert_prizeman_stay_with_me': ['Дорожка «всё остальное»: модель говорит — струнный оркестр (скрипки). Так?'],
    '0468_janis_sprogis_pērļu_zvejnieks': ['Дорожка «ударные»: модель говорит — электронные танцевальные ударные (по составу их быть не должно). Что там на самом деле?',
                                          'Дорожка «рояль / клавиши»: модель говорит — джазовая электрогитара (по составу — рояль Паулса). Что там?'],
    '0208_john_rutter_requiem_pie_jesu': ['Дорожка «гитара» (с 1:48): модель говорит — фортепиано; по партитуре там есть арфа. Что слышите — рояль или арфа?'],
    '1287_paul_mauriat_alla_figaro': ['Дорожка «рояль / клавиши»: модель говорит — скрипки; вы раньше слышали синтезатор. Что там?',
                                     'Дорожка «бас»: модель говорит — это не бас, а бочка (большой барабан). Так?'],
}
TREKI = ['0664_the_swingle_singers_largo', '0048_era_divano', '0006_robert_prizeman_stay_with_me',
         '0468_janis_sprogis_pērļu_zvejnieks', '0208_john_rutter_requiem_pie_jesu', '1287_paul_mauriat_alla_figaro',
         '1250_niagara_soleil_d_hiver', '0930_jane_weaver_i_need_a_connection']
# порядок и простые имена дорожек
DOROZHKI = [('vocals', 'голос — способ 1'), ('uvr_vokal', 'голос — способ 2'), ('drums', 'ударные'), ('bass', 'бас (низ)'),
            ('piano', 'рояль / клавиши'), ('guitar', 'гитара'), ('other', 'всё остальное')]
IMYA = dict(DOROZHKI)
CHAST = {'intro': 'вступление', 'verse': 'куплет', 'chorus': 'припев', 'bridge': 'переход', 'inst': 'проигрыш',
         'solo': 'проигрыш', 'break': 'проигрыш', 'interlude': 'проигрыш', 'outro': 'концовка', 'pre-chorus': 'перед припевом',
         'silence': 'тишина'}


def j(p):
    try: return json.load(open(p, encoding='utf-8'))
    except Exception: return None

def mmss(s): s = int(round(s)); return '%d:%02d' % (s // 60, s % 60)


def voprosy(sloi, mg, est_golos):
    """Конкретные вопросы к уху: где прибор считает, что дорожка вступила или пропала."""
    v = []
    for k, imya in DOROZHKI:
        if k == 'uvr_vokal' or (k == 'vocals' and not est_golos): continue
        ot = sloi.get(k) or []
        if not ot: continue
        if k == 'vocals': imya = 'голос'
        if ot[0][0] >= 3: v.append('%s — вступает %s. Так?' % (imya.capitalize(), mmss(ot[0][0])))
        dyry = sorted(((b2[0] - a2[1], a2[1], b2[0]) for a2, b2 in zip(ot, ot[1:])), reverse=True)
        for dl, a, b in dyry[:1]:
            if dl >= 8: v.append('%s — пропадает с %s до %s. Так?' % (imya.capitalize(), mmss(a), mmss(b)))
    if mg and est_golos:
        # 14.11.2026: дрожание — только слышимое (калибровка ухом: от ±35 центов, 4.5–8 раз в секунду)
        p = mg.get('pryamoj_ton_dolya'); sl = mg.get('slyshimoe_vibrato_gde_s') or []
        if sl: v.append('Голос заметно «дрожит» на долгих нотах около %s. Так?' % ', '.join(mmss(x) for x in sl[:6]))
        elif p is not None and p >= 0.5:
            v.append('Голос тянет ноты ровно, без «дрожания» (так у %d %% долгих нот). Так?' % round(100 * p))
        if mg.get('fraza_s_mediana'):
            v.append('Голос поёт на одном дыхании (до паузы) примерно по %s с, самый длинный кусок без паузы — %s с. Похоже?' % (
                str(round(mg['fraza_s_mediana'])), str(round(mg['fraza_s_max']))))
    return v


def voprosy_chastej(al, sf):
    """Где две программы деления на части расходятся: граница есть у одной и нет у другой (±3 с)."""
    if not sf: return []
    A = [t for t, _ in al[1:]]; S = [t for t, _ in sf[1:] if _ != 'тишина']
    tolko_sf = [t for t in S if not any(abs(t - x) <= 3 for x in A)]
    tolko_al = [t for t in A if not any(abs(t - x) <= 3 for x in S)]
    v = []
    if tolko_sf: v.append('Новая программа (пунктир) ставит начало новой части в %s, старая — нет. Слышно, что там начинается новая часть?'
                          % ', '.join(mmss(t) for t in tolko_sf[:4]))
    if tolko_al: v.append('Старая программа (сплошная линия) ставит начало новой части в %s, новая — нет. Слышно там начало новой части?'
                          % ', '.join(mmss(t) for t in tolko_al[:4]))
    if tolko_sf or tolko_al: v.append('В целом чьи линии точнее совпадают с тем, как вы слышите части песни: сплошные или пунктир?')
    return v


def trek(papka):
    d = BAZA + '/' + papka
    ist = j(d + '/istochnik.json') or {}
    fa = j(d + '/full_analysis.json') or {}
    a = next(iter(fa.values()), {}) if isinstance(fa, dict) else {}
    al = [(s['start'], CHAST.get(s['label'], s['label'])) for s in (a.get('структура_allin1') or {}).get('segments', [])
          if s.get('end', 0) - s.get('start', 0) > 1 and s.get('label') not in ('start', 'end')]
    sf = [(s['start'], CHAST.get(s['label'], s['label'])) for s in (j(d + '/songformer.json') or [])
          if s.get('label') not in ('end',)]
    sl = j(d + '/sloi.json') or {}; mg = j(d + '/manera_golosa.json') or {}
    sv = (j(d + '/SVODKA.json') or {}).get('priznaki') or {}
    est_golos = bool(sv.get('golos_po_stemam'))
    istochniki = {'оригинал': 'file:///' + quote(ist.get('put', '').replace('\\', '/'), safe='/:')}
    if KRUG >= 3:
        for k, imya in RAZDEL:
            if os.path.exists('%s/pilot/razdel/%s.mp3' % (d, k)): istochniki[imya] = '../%s/pilot/razdel/%s.mp3' % (quote(papka), k)
    else:
        for k, imya in DOROZHKI:
            if os.path.exists('%s/pilot/stemy_mp3/%s.mp3' % (d, k)): istochniki[imya] = '../%s/pilot/stemy_mp3/%s.mp3' % (quote(papka), k)
    sloi = {k: v.get('otrezki_s', []) for k, v in (sl.get('sloi') or {}).items()}
    if sl.get('vokal_uvr'): sloi['uvr_vokal'] = sl['vokal_uvr'].get('otrezki_s', [])
    ryady = [(IMYA[k], sloi.get(k, [])) for k, _ in DOROZHKI if k in sloi]
    if sl.get('golos_itog'): ryady.insert(0, ('голос — итог', sl['golos_itog']['otrezki_s']))
    rz = j(d + '/pilot/razdel/razdel.json')
    if KRUG >= 3 and rz:
        import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import numpy as np, sloi as SL
        def akt(db):
            db = np.array(db, float); pk = np.percentile(db, 99)
            return SL.otrezki((db > -55) & (db > pk - 45))
        g = rz.get('gromkost_db_1s') or {}
        ryady = [(imya, akt(g[k])) for k, imya in RAZDEL if k in g and k != 'bez_eha__reverb']
    return {'nazvanie': ist.get('nazvanie', papka), 'dlit': ist.get('dlitelnost_s') or sl.get('dlit_s') or 1,
            'istochniki': istochniki, 'ryady': ryady, 'allin1': al, 'songformer': sf,
            # второй круг (14.11.2026): ответы первого круга записаны в UHO_14112026.md — здесь только новые вопросы
            'voprosy': VOPROSY_KRUG3.get(papka, []) if KRUG >= 3 else
                       (voprosy_chastej(al, sf) + VOPROSY_DOROZHKI.get(papka, [])) if KRUG >= 2 else voprosy(sloi, mg, est_golos),
            'golos': est_golos}


STR = r'''<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Пилот: проверка на слух</title><style>
:root{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#6b6a66;--line:#d9d6cf;--a:#2f6f8f;--b:#c26a2b;--seg:#8a5fb0;--box:#f1eee8}
@media (prefers-color-scheme:dark){:root{--bg:#161615;--fg:#ecebe7;--mut:#a3a19b;--line:#3a3935;--a:#6fb3d4;--b:#e3965c;--seg:#b993dc;--box:#22211f}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,sans-serif;margin:0;padding:16px;max-width:1100px}
h1{font-size:21px;margin:0 0 8px}h2{font-size:18px;margin:34px 0 6px}.mut{color:var(--mut)}
.pojasn{background:var(--box);border-radius:8px;padding:10px 14px;margin:8px 0 4px}.pojasn p{margin:6px 0}
.knopki button{margin:2px 4px 2px 0;padding:4px 9px;border:1px solid var(--line);background:none;color:var(--fg);border-radius:6px;cursor:pointer}
.knopki button.on{border-color:var(--a);color:var(--a);font-weight:600}
audio{width:100%;margin:6px 0}svg{width:100%;display:block;cursor:pointer}
.ryad text{font-size:11px;fill:var(--mut)}.bar{fill:var(--a);opacity:.75}.uvr{fill:var(--b)}.gran{stroke:var(--seg);stroke-width:1}
.glab{font-size:10px;fill:var(--seg)}.kursor{stroke:var(--fg);stroke-width:1.5}
ol{margin:6px 0 0 0;padding-left:22px}li{margin:3px 0}</style></head><body>
<h1>Проверка на слух: что программа «услышала» в восьми треках</h1>
<div class="pojasn">
<p><b>Что здесь.</b> Программа разложила каждый трек на отдельные дорожки — голос, ударные, бас, рояль, гитара и «всё остальное»
(туда попадают струнные, синтезатор, хор, орган — всё, что она не умеет назвать). Каждую дорожку можно послушать отдельно кнопками над плеером;
место в треке при переключении сохраняется.</p>
<p><b>Лента под плеером.</b> Каждая строка — одна дорожка. Синяя полоса — время, когда на этой дорожке что-то звучит, по мнению программы;
пустое место — там тихо. Клик по ленте — трек начинает играть с этого места.</p>
<p><b>Голос — способ 1 и способ 2.</b> Две разные программы отделяют голос от музыки. Первая раскладывает трек на шесть дорожек сразу;
вторая умеет только одно — «голос / всё остальное», зато обычно чище. Если обе видят голос в одном месте, ему больше веры. Вторая — оранжевая строка.</p>
<p><b>Голос — итог</b> (верхняя строка, с 15.11): голос там, где его видят оба способа сразу. По вашим ответам каждый способ
по отдельности иногда «слышит» голос там, где его нет; вместе — нет. Тихий далёкий хор оба пока теряют.</p>
<p><b>Фиолетовые линии</b> — где, по мнению программы, начинается новая часть песни: вступление, куплет, припев, переход, проигрыш, концовка.
Сплошные сверху — программа, которой мы пользуемся сейчас; пунктир снизу — новая, более точная по заявлению авторов (её ещё не запускали).</p>
<p><b>Третий круг (16.11): голоса.</b> Новая, более сильная программа отделила голос от музыки и затем поделила его
на части: солист отдельно от хора, мужские голоса отдельно от женских (высоких), голос без эха помещения и отдельно само эхо.
Кнопки над плеером — эти дорожки; лента показывает, когда на каждой звучит голос. В инструментальной Alla Figaro голосов нет
— если на её дорожках что-то есть, это ошибка. Вопрос к уху: правильно ли поделилось.</p>
<p><b>Второй круг (отвечен).</b> Ваши ответы первого круга записаны (UHO_14112026.md). Теперь вопросы только
про части песни: где две программы по-разному отмечают начало новой части (куплета, припева, проигрыша). Сплошные линии сверху —
старая программа, пунктир снизу — новая.</p>
<p><b>Что от вас нужно.</b> Под каждым треком — несколько утверждений с таймкодами. Кликните в это место ленты, послушайте и ответьте
«да / нет / где не так». Программам верит только ваше ухо: если она часто ошибается, её не берём.</p>
</div>
<div id="v"></div><script>
const D=__DATA__;
const fmt=s=>{s=Math.max(0,s);return Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0')};
D.forEach((t,ti)=>{
 const box=document.createElement('section');
 box.innerHTML=`<h2>${ti+1}. ${t.nazvanie}</h2><div class="knopki"></div><audio controls preload="none"></audio><div class="lenta"></div>`+
  (t.voprosy.length?`<div class="pojasn"><b>Проверьте:</b><ol>${t.voprosy.map(q=>`<li>${q}</li>`).join('')}</ol></div>`:'')+
  (t.golos?'':`<p class="mut">Голоса в этом треке по дорожкам нет — строки голоса здесь показывают просочившийся инструмент.</p>`);
 document.getElementById('v').appendChild(box);
 const au=box.querySelector('audio'),kn=box.querySelector('.knopki');
 Object.entries(t.istochniki).forEach(([im,src],i)=>{const b=document.createElement('button');b.textContent=im;
  b.onclick=()=>{const tt=au.currentTime,ig=!au.paused;au.src=src;au.addEventListener('loadedmetadata',()=>{au.currentTime=tt;if(ig)au.play()},{once:true});au.load();
   kn.querySelectorAll('button').forEach(x=>x.classList.remove('on'));b.classList.add('on')};
  kn.appendChild(b);if(i==0){au.src=src;b.classList.add('on')}});
 const H=18,L=130,Wd=1000,top=16,hh=top+t.ryady.length*H+18,x=v=>L+(Wd-L-4)*v/t.dlit;
 let s=`<svg viewBox="0 0 ${Wd} ${hh}" class="ryad">`;
 t.ryady.forEach(([im,ot],i)=>{const y=top+i*H;s+=`<text x="0" y="${y+12}">${im}</text><line x1="${L}" x2="${Wd}" y1="${y+H-2}" y2="${y+H-2}" stroke="var(--line)"/>`;
  for(const [a,b] of ot)s+=`<rect class="bar ${im.includes('способ 2')?'uvr':''}" x="${x(a)}" y="${y+3}" width="${Math.max(1,x(b)-x(a))}" height="${H-7}"><title>${im}: ${fmt(a)}–${fmt(b)}</title></rect>`});
 for(const [a,l] of t.allin1)s+=`<line class="gran" x1="${x(a)}" x2="${x(a)}" y1="10" y2="${hh-16}"/><text class="glab" x="${x(a)+2}" y="9">${l}</text>`;
 for(const [a,l] of t.songformer)s+=`<line class="gran" stroke-dasharray="3 3" x1="${x(a)}" x2="${x(a)}" y1="14" y2="${hh-10}"/><text class="glab" x="${x(a)+2}" y="${hh-1}">${l}</text>`;
 for(let m=0;m<t.dlit;m+=30)s+=`<text x="${x(m)}" y="${hh-12}">${fmt(m)}</text>`;
 s+=`<line class="kursor" x1="${L}" x2="${L}" y1="0" y2="${hh}"/></svg>`;
 const le=box.querySelector('.lenta');le.innerHTML=s;const sv=le.querySelector('svg'),ku=sv.querySelector('.kursor');
 sv.onclick=e=>{const r=sv.getBoundingClientRect(),px=(e.clientX-r.left)*Wd/r.width;if(px<L)return;au.currentTime=(px-L)/(Wd-L-4)*t.dlit;au.play()};
 au.ontimeupdate=()=>{const v=x(au.currentTime);ku.setAttribute('x1',v);ku.setAttribute('x2',v)};
});</script></body></html>'''


if __name__ == '__main__':
    data = [trek(p) for p in TREKI if os.path.isdir(BAZA + '/' + p)]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, 'w', encoding='utf-8').write(STR.replace('__DATA__', json.dumps(data, ensure_ascii=False)))
    print('страница:', OUT, '| треков', len(data), '| вопросов', sum(len(t['voprosy']) for t in data))
    for t in data: print(' ', t['nazvanie'][:40], '|', ' / '.join(t['voprosy'])[:400])
