/* English: the lines the game puts together while it runs (days, fares, times, places...).
   Each rule is [pattern, (match, tr) => English]. The pattern is tried on the whole text of one screen line, after lang/en.json
   found nothing for it. tr() translates a piece (a place, a sign...) and gives it back as it was when it has no English yet. */
(function () {
  var KN = {'零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9};
  /* 一 → 1, 十二 → 12, 二十 → 20, 二十三 → 23 */
  var K = function (s) { if (/^\d+$/.test(s)) return +s; var i = s.indexOf('十'); if (i < 0) return KN[s] || 0; return (i ? KN[s.slice(0, i)] : 1) * 10 + (KN[s.slice(i + 1)] || 0); };
  var N = '([零一二三四五六七八九十\\d]+)';
  /* 1,200円 → ¥1,200 */
  var Y = function (s) { return s.replace(/^([−-]?)([\d,]+)円$/, '$1¥$2'); }, YEN = '([−-]?[\\d,]+円)';
  var cap1 = function (s) { return s.charAt(0).toUpperCase() + s.slice(1); };
  var low1 = function (s) { return /^[A-Z][a-z]/.test(s) && !/^(I|Mr|Mrs|Ms|Kaminita|Kitamaki|Suijin|Shimochihara|Kokuwabara|Tsukio|Togisawa|Senpei|Route|Car)\b/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s; };
  var end = function (s) { return s.replace(/[.。]?$/, '.'); };
  var noEnd = function (s) { return s.replace(/[.。]$/, ''); };
  /* 午後九時五分 → 9:05 p.m. */
  var T = function (s) { var m = /^(午前零|午後([零一二三四五六七八九十]+))時(?:([零一二三四五六七八九十]+)分)?$/.exec(s); if (!m) return null; var h = m[2] ? K(m[2]) : 12, n = m[3] ? K(m[3]) : 0; return h + ':' + (n < 10 ? '0' : '') + n + (m[2] ? ' p.m.' : ' a.m.'); };
  /* who they are, for he / she */
  var HE = function (x) { return /woman|lady|girl|grandma|old woman|granny/i.test(x) ? 'She' : /man|boy|student|grandpa/i.test(x) ? 'He' : 'They'; };
  /* the first words of a thing left in the car, as the game cuts them (before が / を) */
  var THING = {'刺繍のハンカチ': 'an embroidered handkerchief', '名刺入れ': 'a card case', '生徒手帳': 'a student handbook', '老眼鏡': 'a pair of reading glasses', '古い腕時計': 'an old wristwatch',
    '止まった腕時計': 'a stopped wristwatch', '川の石': 'a river stone', '白い花': 'a white flower', '車の鍵': 'a car key'};
  var thing = function (s) { return THING[s] || s; };
  /* where they were standing */
  var AT = {'停留所': 'at the bus stop', '電話ボックス': 'in the phone box', '店の前': 'in front of the shop', '門の前': 'by the gate', '故障車のそば': 'by the broken-down car', '林道の入口': 'where the forest road begins', '診療所の前': 'in front of the clinic'};
  var KAII = function (k) { return k === '怪異' ? 'not human' : 'human'; };
  var PLATE = '上仁田55 あ 41-07', PLATE_EN = 'Kaminita 55, A, 41-07';
  var place = function (tr, s) { return tr(s); };
  /* the signs are joined with 、 and a sign can hold a 、 of its own: take the longest run of pieces the dictionary knows */
  var SIGNS = function (s, tr) { var d = (self.TT_DICT && self.TT_DICT.s) || {}, p = s.split('、'), o = [], i = 0, j, k; while (i < p.length) { for (j = p.length; j > i + 1; j--) if (d[p.slice(i, j).join('、')]) break; k = p.slice(i, j).join('、'); o.push(noEnd(tr(k))); i = j; } return o.join('; '); };
  var D = function () { return (self.TT_DICT && self.TT_DICT.s) || {}; };
  return [
    [/^お守り　(あり|なし)$/, function (m) { return m[1] === 'あり' ? 'Charm: kept' : 'Charm: none'; }],
    /* the days */
    [new RegExp('^' + N + '日目$'), function (m) { return 'Day ' + K(m[1]); }],
    [new RegExp('^七月' + N + '日　夏祭り' + N + '日目$'), function (m) { return 'July ' + K(m[1]) + ' · Festival, day ' + K(m[2]); }],
    [new RegExp('^(七月' + N + '日　夏祭り' + N + '日目)　(.+)$'), function (m, tr) { return tr(m[1]) + ' · ' + tr(m[4]); }],
    [new RegExp('^' + N + '日目　(.+)$'), function (m, tr) { return 'Day ' + K(m[1]) + ' · ' + tr(m[2]); }],
    [/^(?:午前零|午後[零一二三四五六七八九十]+)時(?:[零一二三四五六七八九十]+分)?$/, function (m) { return T(m[0]); }],
    [/^((?:午前零|午後[零一二三四五六七八九十]+)時(?:[零一二三四五六七八九十]+分)?)　車庫に戻る$/, function (m) { return T(m[1]) + ' · Back to the depot'; }],
    [/^(\d+:\d\d)〜(\d+:\d\d)$/, function (m) { return m[1] + '–' + m[2]; }],
    [/^([零一二三四五六七八九十]+)、$/, function (m) { return K(m[1]) + '.'; }],
    /* money */
    [/^乗せなかった。朝、(.+)に煙草の吸い殻が十本、並んでいた$/, function (m, tr) { return "Didn't pick them up. In the morning, ten cigarette butts lay in a row " + (AT[m[1]] || 'there') + '.'; }],
    [/^(ラジオが、ひとりでに鳴っている|ラジオは、止まっている)(。うしろの客も、いない)$/, function (m, tr) { return end(tr(m[1])) + ' The passenger in the back is gone, too.'; }],
    [new RegExp('^' + YEN + '$'), function (m) { return Y(m[1]); }],
    [new RegExp('^今夜のノルマ　' + YEN + '（昨日の不足分など、' + YEN + ' を足した額）$'), function (m) { return "Tonight's quota: " + Y(m[1]) + ' (plus ' + Y(m[2]) + ' short from last night and the like)'; }],
    [new RegExp('^今夜のノルマ　' + YEN + '（忘れ物のお礼 ' + YEN + ' を引いた額）$'), function (m) { return "Tonight's quota: " + Y(m[1]) + ' (less ' + Y(m[2]) + ', the reward for a lost item)'; }],
    /* 2026-12-23: the call for one more, and what it does to the next quota */
    [new RegExp('^今夜のノルマ　' + YEN + '（昨日の無線の配車などの分、' + YEN + ' を(引いた|足した)額）$'), function (m) { return "Tonight's quota: " + Y(m[1]) + ' (' + (m[3] === '引いた' ? 'less ' : 'plus ') + Y(m[2]) + " from last night's radio dispatch and the like)"; }],
    [new RegExp('^会社の配車を断ると、明日のノルマに' + YEN + 'が足されます$'), function (m) { return "Turn down a dispatch from the office and " + Y(m[1]) + " is added to tomorrow's quota."; }],
    [new RegExp('^迎えに行った。明日のノルマから' + YEN + 'を引く$'), function (m) { return 'Went to the pickup. ' + Y(m[1]) + " off tomorrow's quota."; }],
    [new RegExp('^断った。明日のノルマに' + YEN + 'を足す$'), function (m) { return 'Turned it down. ' + Y(m[1]) + " added to tomorrow's quota."; }],
    [/^([^／]+?)で、お客さまがお待ちです。(どうぞ。)?(」?)$/, function (m, tr) { return 'A passenger is waiting at ' + tr(m[1]) + '.' + (m[2] ? ' Over.' : '') + (m[3] ? '”' : ''); }],
    [/^([^／]+?)に、お一人いらっしゃいます。お迎え願います。(どうぞ。)?(」?)$/, function (m, tr) { return "There's one person at " + tr(m[1]) + '. Please pick them up.' + (m[2] ? ' Over.' : '') + (m[3] ? '”' : ''); }],
    [new RegExp('^ノルマの' + YEN + 'に、届いた。$'), function (m) { return 'You made the ' + Y(m[1]) + ' quota.'; }],
    [/^無線が鳴った。$/, function () { return 'The radio crackled.'; }],
    [/^([^／]+?)まで、お迎えをお願いします。(どうぞ。)?(」?)$/, function (m, tr) { return 'Please go to ' + tr(m[1]) + ' for a pickup.' + (m[2] ? ' Over.' : '') + (m[3] ? '”' : ''); }],
    [/^(.+?)の神戸様、お迎え願います。どうぞ。$/, function (m, tr) { return 'A pickup at ' + tr(m[1]) + ', for Mr. Kanbe, please. Over.'; }],
    [/^(.+?)の神戸様、お乗せになりましたか。……了解しました。どうぞ。$/, function (m, tr) { return 'Have you picked up Mr. Kanbe at ' + tr(m[1]) + '? …Understood. Over.'; }],
    [/^「(三号車(?:、三号車)?。(?:もう一人だけ、お願いします|上がる前に、すみません|いま、お電話がありました)。)$/, function (m, tr) { return '“' + tr(m[1]); }],
    [/^(迎えに行った|応じなかった)。会社の控えには、この配車は残っていない$/, function (m) { return (m[1] === '応じなかった' ? 'Did not respond.' : 'Went to the pickup.') + ' The office has no record of this dispatch.'; }],
    [/^(.+?)は、この先だ$/, function (m, tr) { return cap1(tr(m[1])) + ' is up ahead.'; }],
    [new RegExp('^今夜のノルマ　' + YEN + '$'), function (m) { return "Tonight's quota: " + Y(m[1]); }],
    [new RegExp('^（忘れ物のお礼 ' + YEN + ' を引いた額）$'), function (m) { return '(less ' + Y(m[1]) + ', the reward for a lost item)'; }],
    [new RegExp('^（昨日の不足分など、' + YEN + ' を足した額）$'), function (m) { return "(plus " + Y(m[1]) + " short from last night and the like)"; }],
    [new RegExp('^' + YEN + '　／　ノルマ ' + YEN + '$'), function (m) { return 'Takings ' + Y(m[1]) + '  /  Quota ' + Y(m[2]); }],
    [new RegExp('^本日の売上　' + YEN + '／ノルマの' + YEN + 'に、届いた。$'), function (m) { return "Today's takings: " + Y(m[1]) + '／You made the ' + Y(m[2]) + ' quota.'; }],
    [new RegExp('^配車係は、何も言わずに' + YEN + 'を引いた$'), function (m) { return 'The dispatcher docked ' + Y(m[1]) + ' without a word'; }],
    [new RegExp('^ノルマ ' + YEN + ' を達成$'), function (m) { return 'Made the ' + Y(m[1]) + ' quota'; }],
    [new RegExp('^ノルマ ' + YEN + ' に届かず。配車係の赤鉛筆。「(.+)」$'), function (m, tr) { return 'Short of the ' + Y(m[1]) + " quota. The dispatcher's red pencil: “" + noEnd(tr(m[2])) + '.”'; }],
    [new RegExp('^(.+?)　' + YEN + '$'), function (m, tr) { return tr(m[1]) + ' · ' + Y(m[2]); }],
    /* the dispatch radio */
    [/^無線 (\d+)$/, function (m) { return 'Dispatch ' + m[1]; }],
    [/^無線の問い合わせ　あと(\d+)回$/, function (m) { return 'Calls to dispatch left: ' + m[1]; }],
    [/^(.+?)の神戸様、お迎え願います$/, function (m, tr) { return 'A pickup at ' + tr(m[1]) + ', for Mr. Kanbe, please.'; }],
    [/^(.+?)の神戸様から、お電話です。車が、まだ来ないそうです。どうぞ。$/, function (m, tr) { return 'Mr. Kanbe at ' + tr(m[1]) + " is on the phone. He says the car still hasn't come. Over."; }],
    [/^(.+?)の神戸様、お乗せになりましたか。了解しました$/, function (m, tr) { return 'Have you picked up Mr. Kanbe at ' + tr(m[1]) + '? …Understood.'; }],
    /* the previous driver, the endings */
    [/^前の運転手のこと[（ ](\d+)／(\d+)）?$/, function (m) { return 'The previous driver (' + m[1] + '/' + m[2] + ')'; }],
    [new RegExp('^前の運転手のことで、知らないままのことが、あと' + N + 'つ$'), function (m) { var n = K(m[1]); return n + (n === 1 ? ' thing' : ' things') + ' about the previous driver you never learned'; }],
    [new RegExp('^(結末三　表彰状　／　ゲームクリア)　　前の運転手のことで、知らないままのことが、あと' + N + 'つ$'), function (m, tr) { var n = K(m[2]); return tr(m[1]).replace(/\s*／\s*/, ' / ') + '   ' + n + (n === 1 ? ' thing' : ' things') + ' about the previous driver you never learned'; }],
    [/^見た結末 (.+)$/, function (m) { return 'Endings seen: ' + m[1].split('・').map(function (k) { return K(k); }).join(', '); }],
    [new RegExp('^日報は、' + N + '日目の夜が、白紙だった。$'), function (m) { return 'In the log, the night of day ' + K(m[1]) + ' was blank.'; }],
    [new RegExp('^(七日間|' + N + '日目まで)の乗務の記録が、残っている。$'), function (m) { return m[2] ? 'Your record of shifts up to day ' + K(m[2]) + ' is still here.' : 'Your record of all seven nights is still here.'; }],
    [new RegExp('^(七日間|' + N + '日目まで)の乗務の記録が、残っている。／はじめから乗務すると、その記録は消える。$'), function (m) { return (m[2] ? 'Your record of shifts up to day ' + K(m[2]) + ' is still here.' : 'Your record of all seven nights is still here.') + '／Starting from the beginning will erase it.'; }],
    [/^心得まで進んだ記録が、残っている。／はじめから乗務すると、その記録は消える。$/, function () { return 'You have read as far as the rules; that is still on record.／Starting from the beginning will erase it.'; }],
    [new RegExp('^三号車の運転手は、' + N + '日目の夜に亡くなっていた。$'), function (m) { return 'The driver of Car 3 died on the night of day ' + K(m[1]) + '.'; }],
    [new RegExp('^「車内に残されていた乗務日報は、(?:' + N + '日目の夜で|ある夜を最後に)、途切れていました」$'), function (m) { return m[1] ? '“The driver\'s log left in the car stops on the night of day ' + K(m[1]) + '.”' : '“The driver\'s log left in the car stops after one particular night.”'; }],
    [/^「車は、ガードレールを突き破って転落したとみられています。カーラジオは、(切られたまま|雑音を流したまま)だったということです」$/, function (m) { return '“The car is believed to have gone through the guardrail and over the edge. The car radio was ' + (m[1] === '切られたまま' ? 'reportedly switched off.”' : 'reportedly still playing static.”'); }],
    /* the ride */
    [/^旧道に入る。(.+?)は、この先だ。(.+)$/, function (m, tr) { return 'Onto the old road. ' + cap1(tr(m[1])) + ' is up ahead. ' + end(tr(m[2])); }],
    [/^(.+?)まで、でしたね$/, function (m, tr) { return noEnd(cap1(tr(m[1]))) + ', was it?'; }],
    [/^いえ、(.+?)……あ、違いました。(.+?)です$/, function (m, tr) { return 'No, ' + tr(m[1]) + '… oh, I\'m sorry. ' + cap1(tr(m[2])) + '.'; }],
    [/^(.+?)……失礼、(.+?)でした$/, function (m, tr) { return cap1(tr(m[1])) + '… excuse me. ' + cap1(tr(m[2])) + ', I meant.'; }],
    [/^え、(.+?)……じゃなくて、(.+?)です$/, function (m, tr) { return 'Uh, ' + tr(m[1]) + '… no, wait. ' + cap1(tr(m[2])) + '.'; }],
    [/^(.+?)……あら、違うわね。(.+?)よ$/, function (m, tr) { return cap1(tr(m[1])) + '… oh, no, that\'s wrong. ' + cap1(tr(m[2])) + ', dear.'; }],
    [/^(.+?)……いや、(.+?)だ$/, function (m, tr) { return cap1(tr(m[1])) + '… no. ' + cap1(tr(m[2])) + '.'; }],
    [/^ミラーを見た。(.+?)には、もう誰もいなかった$/, function (m, tr) { return 'I looked in the mirror. There was no one ' + (AT[m[1]] || 'at ' + low1(tr(m[1]))) + ' anymore.'; }],
    [/^見覚えのある顔だ。(.+?)。こちらに気づいて、会釈した$/, function (m, tr) { var x = noEnd(tr(m[1])); return 'A face I know. ' + cap1(x) + '. ' + HE(x) + ' noticed me, and bowed.'; }],
    [/^後日、(.+?)を見かけた。あの夜は、タクシーに乗っていないという$/, function (m, tr) { var x = noEnd(tr(m[1])); return 'Later, I saw ' + low1(x) + ' again. ' + HE(x) + ' said ' + HE(x).toLowerCase().replace('she', 'she').replace('they', 'they') + " hadn't taken a taxi that night."; }],
    [/^助手席に、(.+?)がある。会社に、届けたはずだった$/, function (m) { return 'On the passenger seat: ' + thing(m[1]) + ". I was sure I'd handed it in."; }],
    [/^持ち帰った。朝、枕もとの畳が、(.+?)の形に濡れていた$/, function (m) { return 'I took it home. In the morning, the tatami by my pillow was wet in the shape of ' + thing(m[1]) + '.'; }],
    [/^後部座席に、忘れ物がある。／(.+)。$/, function (m, tr) { return 'Something was left on the back seat.／' + end(cap1(tr(m[1]))); }],
    [/^お送りした。(.+)$/, function (m, tr) { return 'I got them there. ' + end(tr(m[1])); }],
    [/^途中で降りていただいた。(.+?)は、しばらく、この道に立たなかった$/, function (m, tr) { return 'I let them off partway. For a while, ' + low1(noEnd(tr(m[1]))) + " didn't stand by this road."; }],
    [/^途中で降りていただいた。後部座席が濡れていた。(.+)$/, function (m, tr) { return 'I let them off partway. The back seat was wet. ' + end(tr(m[1])); }],
    [/^途中で降りていただいた。(.+)$/, function (m, tr) { return 'I let them off partway. ' + end(tr(m[1])); }],
    [/^雑音に、(女|男)の声が混じっていた$/, function (m) { return "A " + (m[1] === '女' ? "woman's" : "man's") + ' voice was mixed in with the static'; }],
    [new RegExp('^ほか' + N + '人を見送った$'), function (m) { var n = K(m[1]); return 'Drove past ' + n + (n === 1 ? ' other' : ' others'); }],
    /* the answers at the end of a night */
    [new RegExp('^' + N + '人目（(.+?)）は(怪異|人間)。(.*)$'), function (m, tr) { var n = K(m[1]), o = ['', '1st', '2nd', '3rd'][n] || n + 'th'; return cap1(o) + ' passenger (' + tr(m[2]) + '): ' + KAII(m[3]) + '.' + (m[4] ? ' ' + tr(m[4]) : ''); }],
    [/^出ていた異変：(.+?)。通じない口実：(.+?)。$/, function (m, tr) { var s = m[1] === 'まだ何も出ていなかった' ? noEnd(tr(m[1])) : SIGNS(m[1], tr); return 'Signs: ' + s + '. The excuse that would not work: ' + noEnd(low1(tr(m[2]))) + '.'; }],
    [/^(.+?)だけの、ふつうの客。$/, function (m, tr) { return 'An ordinary passenger who ' + noEnd(low1(tr(m[1]))) + ', nothing more.'; }],
    [/^(白紙の時間は、[^。]+)。(.+)$/, function (m, tr) { return end(tr(m[1])) + ' ' + tr(m[2]); }],
    [/^乗せていた客（(.+?)）は(怪異。気がついたときには、いなくなっていた|人間。車が停まったあと、歩いて帰った)。$/, function (m, tr) { return 'The passenger aboard (' + tr(m[1]) + ') was ' + (m[2].charAt(0) === '怪' ? 'not human. By the time I noticed, they were gone.' : 'human. They walked home after the car stopped.'); }],
    [/^白紙の時間の客（(.+?)）は怪異。(.+)$/, function (m, tr) { return 'The passenger in the blank hours (' + tr(m[1]) + ') was not human. ' + tr(m[2]); }],
    [/^通達は、会社が書いたものではなかった（朱印がない）。$/, function () { return 'The notice was not written by the company (no red seal).'; }],
    [/^通達は、本物。$/, function () { return 'The notice was genuine.'; }],
    [/^(\d+:\d\d)に見送ったのは(怪異|人間)。$/, function (m) { return 'The one I drove past at ' + m[1] + ' was ' + KAII(m[2]) + '.'; }],
    /* the radio */
    [/^ラジオ（(女|男)の声）$/, function (m) { return 'Radio (' + (m[1] === '女' ? "a woman's" : "a man's") + ' voice)'; }],
    [/^ラジオ（(女|男)の声）　(.+)$/, function (m, tr) { return 'Radio (' + (m[1] === '女' ? "a woman's" : "a man's") + ' voice)  ' + tr(m[2]); }],
    [/^ラジオ　(.+)$/, function (m, tr) { return 'Radio: ' + tr(m[1]); }],
    [new RegExp('^……続いて、車の、お知らせです。' + PLATE + '。白い、タクシーです$'), function () { return '…Next, a notice about a car. ' + PLATE_EN + '. A white taxi.'; }],
    [new RegExp('^……' + PLATE + 'の、運転手さん。後ろを、見ないでください$'), function () { return '…To the driver of ' + PLATE_EN + '. Please, do not look behind you.'; }],
    [new RegExp('^……ナンバー、' + PLATE + '。この車は、去年の夏から$'), function () { return '…Plate number ' + PLATE_EN + '. This car, since last summer,'; }],
    /* settings, tools */
    [/^(.+)のキー$/, function (m, tr) { return tr(m[1]) + ' key'; }],
    [/^(\d+)度$/, function (m) { return m[1] + '°'; }],
    [/^画像を読み込めませんでした (.+)$/, function (m) { return 'Could not load an image: ' + m[1]; }],
    [/^(\d+ \/ \d+)　(.+)$/, function (m, tr) { return m[1] + '  ' + tr(m[2]); }],
    /* v2.26 the driver's own words, given back to him */
    [/^(.+[^。？…])……$/, function (m, tr) { var t = tr(m[1]); return t === m[1] ? null : t.replace(/[.?]$/, '') + '…'; }],
    /* last: two pieces the dictionary knows, put one after the other (。 or 」 between them) */
    [/^.+[。」、]\s*.+$/, function (m) { var s = m[0], d = D(), i, a, b; for (i = 1; i < s.length; i++) { if ('。」、'.indexOf(s.charAt(i - 1)) < 0) continue; a = s.slice(0, i).trim(); b = s.slice(i).trim(); if (d[a] && d[b]) return d[a] + ' ' + d[b]; } return null; }]
  ];
})()
