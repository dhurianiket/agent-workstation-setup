#!/usr/bin/env python3
"""Turn ANY script into a stage-type-motion plan (plan.js): one line = one beat = one world, one idea.

  python3 plan.py script.txt -o film/plan.js [--vertical | --horizontal] [--house] [--timing timing.json] [--handle @name]

Script line format (everything but the text is optional):
    lead words | KEYWORD   [world=red] [prop=🐎] [mode=ember] [card=web] [solid] [strike] [cond] [crowd] [spot]
                           [label=small caps line] [trans=whip|glitch|zoom|dip|cut] [dur=2.2] [scene=customName]
Without "|", the last 1-2 strong words become the KEYWORD (uppercase + full stop) and the rest the lead.
Without prop=, a prop is chosen from the keyword and the line (emoji -> glyph-particle figure; UI words -> card).
"na/nahi/no/not/isn't/without" before the keyword turns on the strike (cross-out) unless [nostrike].
Worlds rotate so no two beats in a row share one. --house uses only house-safe worlds (no navy / near-black);
default worlds include the reference's navy and ink.
--timing: {"lines":[{"start":s,"end":e,"words":[{"w":..,"start":..}]}...]} from Whisper (one entry per script line);
beats then start exactly when the voice says the line, and the keyword lands on its spoken word.
"""
import argparse, json, re

EMOJI = {  # keyword (lower, any language we write in) -> emoji silhouette
    'horse': '🐎', 'ghoda': '🐎', 'run': '🏃', 'runner': '🏃', 'race': '🏃', 'daud': '🏃', 'fast': '🏃', 'speed': '🏃', 'tez': '🏃', 'jaldi': '🏃',
    'money': '💰', 'paisa': '💰', 'paise': '💰', 'income': '💰', 'earn': '💰', 'kamai': '💰', 'rich': '💰', 'dollar': '💵', 'cash': '💵', 'free': '🎁', 'gift': '🎁',
    'ai': '🤖', 'robot': '🤖', 'bot': '🤖', 'agent': '🤖', 'chatbot': '🤖', 'brain': '🧠', 'dimag': '🧠', 'think': '🧠', 'soch': '🧠', 'idea': '💡', 'idea.': '💡',
    'time': '⏰', 'waqt': '⏰', 'samay': '⏰', 'second': '⏱️', 'minute': '⏱️', 'clock': '⏰', 'year': '📅', 'saal': '📅', 'today': '📅', 'aaj': '📅',
    'win': '🏆', 'winner': '🏆', 'jeet': '🏆', 'talent': '🏆', 'trophy': '🏆', 'result': '🏆', 'success': '🏆', 'best': '🏆', 'quality': '💎', 'premium': '💎',
    'rocket': '🚀', 'launch': '🚀', 'growth': '🚀', 'grow': '📈', 'viral': '🚀', 'views': '👁️', 'eye': '👁️', 'dekho': '👁️', 'notice': '👁️', 'noticed': '👁️', 'watch': '👁️',
    'code': '💻', 'coding': '💻', 'developer': '💻', 'laptop': '💻', 'computer': '💻', 'phone': '📱', 'mobile': '📱', 'app': '📱', 'reel': '📱', 'scroll': '📱', 'scrolling': '📱',
    'camera': '🎥', 'video': '🎬', 'film': '🎬', 'editor': '🎬', 'edit': '🎬', 'movie': '🎬', 'music': '🎧', 'sound': '🎧', 'voice': '🎙️', 'awaaz': '🎙️', 'mic': '🎙️',
    'design': '✏️', 'designer': '🖋️', 'draw': '✍️', 'write': '✍️', 'likho': '✍️', 'script': '📜', 'story': '📖', 'book': '📖', 'learn': '📚', 'seekho': '📚',
    'lock': '🔒', 'secret': '🔒', 'safe': '🔒', 'key': '🔑', 'fire': '🔥', 'hot': '🔥', 'power': '⚡', 'energy': '⚡', 'bijli': '⚡', 'magic': '✨', 'jadoo': '✨',
    'world': '🌍', 'duniya': '🌍', 'global': '🌍', 'home': '🏠', 'ghar': '🏠', 'build': '🏗️', 'building': '🏗️', 'bana': '🏗️', 'banao': '🏗️', 'team': '👥', 'log': '👥', 'people': '👥',
    'heart': '❤️', 'love': '❤️', 'pyaar': '❤️', 'follow': '❤️', 'chat': '💬', 'comment': '💬', 'message': '💬', 'mail': '📧', 'email': '📧', 'search': '🔍', 'dhundo': '🔍',
    'target': '🎯', 'goal': '🎯', 'focus': '🎯', 'star': '⭐', 'king': '👑', 'boss': '👑', 'game': '🎮', 'gaming': '🎮', 'chess': '♟️', 'mountain': '⛰️', 'top': '⛰️', 'sleep': '😴', 'sleeping': '😴', 'sota': '😴',
}
CARD = {'website': 'web', 'websites': 'web', 'web': 'web', 'site': 'web', 'poster': 'poster', 'posters': 'poster', 'chart': 'chart', 'growth': 'chart', 'data': 'chart',
        'animation': 'chart', 'animations': 'chart', 'code': 'code', 'prompt': 'code', 'terminal': 'code', 'dashboard': 'chart'}
STOP = set('the a an to of is are was it this that and or in on for with ka ki ke ko se hai hain ho tha thi par aur bhi ek ye wo yeh woh mein me na nahi no not'.split())
NEG = re.compile(r"\b(na|nahi|nahin|no|not|isn't|isnt|without|bina)\b\s*$", re.I)
HOUSE = ['red', 'cream', 'emerald', 'crimson', 'teal', 'gold']
REF = ['red', 'navy', 'teal', 'cream', 'crimson', 'ink', 'emerald']

def parse(line):
    tags = dict(); line = re.sub(r'\[(\w+)(?:=([^\]]*))?\]', lambda m: tags.__setitem__(m.group(1), m.group(2) if m.group(2) is not None else True) or '', line).strip()
    if '|' in line: lead, key = [x.strip() for x in line.split('|', 1)]
    else:
        w = line.split(); n = 2 if len(w) > 3 and w[-2].lower().strip('.,!?') not in STOP else 1
        lead, key = ' '.join(w[:-n]), ' '.join(w[-n:])
    key = key.upper().rstrip(',') ; key = key if key[-1:] in '.!?' else key + '.'
    return lead, key, tags

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('script'); ap.add_argument('-o', '--out', default='plan.js'); g = ap.add_mutually_exclusive_group()
    g.add_argument('--vertical', action='store_true', default=True); g.add_argument('--horizontal', action='store_true')
    ap.add_argument('--house', action='store_true'); ap.add_argument('--timing'); ap.add_argument('--handle'); ap.add_argument('--fps', type=int, default=60)
    a = ap.parse_args()
    lines = [l.strip() for l in open(a.script, encoding='utf-8') if l.strip() and not l.startswith('#')]
    tim = json.load(open(a.timing))['lines'] if a.timing else None
    order = HOUSE if a.house else REF; beats = []; last = None; trans_cycle = ['whip', 'glitch', 'whip', 'zoom', 'whip', 'dip']
    for i, l in enumerate(lines):
        lead, key, t = parse(l); words = re.findall(r"[\w']+", (key + ' ' + lead).lower())
        world = t.get('world') or next(w for w in (order[(i + k) % len(order)] for k in range(len(order))) if w != last); last = world
        b = {'world': world, 'lead': lead, 'key': key, 'trans': t.get('trans', 'cut' if i == 0 else trans_cycle[i % len(trans_cycle)])}
        nw = len(lead.split()) + len(key.split()); b['dur'] = float(t.get('dur', round(max(1.6, .9 + .3 * nw), 2)))
        if t.get('label'): b['label'] = t['label']
        if (t.get('strike') or NEG.search(lead)) and not t.get('nostrike'): b['strike'] = True
        if t.get('cond'): b['cond'] = True
        if t.get('scene'): b['scene'] = t['scene']
        if t.get('crowd'): b['prop'] = {'type': 'crowd', 'hi': bool(t.get('hi', True)), 'hiAt': .25}; b['cond'] = True
        elif t.get('spot'): b['prop'] = {'type': 'spot'}
        elif t.get('card') or any(w in CARD for w in words[:len(key.split())]):
            b['prop'] = {'type': 'card', 'kind': t.get('card') if isinstance(t.get('card'), str) else next(CARD[w] for w in words if w in CARD), 'title': key.rstrip('.!?')[:10]}
        else:
            em = t.get('prop') or next((EMOJI[w] for w in words if w in EMOJI), '✨')
            b['prop'] = {'type': 'solid' if t.get('solid') else 'glyph', 'emoji': em}
            if t.get('mode'): b['prop']['mode'] = t['mode']
        if tim and i < len(tim):
            L = tim[i]; nxt = tim[i + 1]['start'] if i + 1 < len(tim) else L['end'] + .6; b['dur'] = round(nxt - L['start'], 3)
            ws = L.get('words') or []; nl = len(lead.split())
            if ws:
                b['leadTimes'] = [round(w['start'] - L['start'], 3) for w in ws[:nl]]
                if len(ws) > nl: b['keyAt'] = round(ws[nl]['start'] - L['start'], 3)
            b['_t0'] = L['start']
        beats.append(b)
    if tim and tim[0]['start'] > 0: beats[0]['dur'] += tim[0]['start']; beats[0]['leadTimes'] = [x + tim[0]['start'] for x in beats[0].get('leadTimes', [])]; beats[0]['keyAt'] = beats[0].get('keyAt', 0) + tim[0]['start'] if 'keyAt' in beats[0] else None
    for b in beats: b.pop('_t0', None); [b.pop(k) for k in [k for k, v in b.items() if v is None]]
    w, h = (1920, 1080) if a.horizontal else (1080, 1920)
    plan = {'w': w, 'h': h, 'fps': a.fps, 'handle': a.handle, 'beats': beats}
    open(a.out, 'w', encoding='utf-8').write('window.PLAN = ' + json.dumps(plan, ensure_ascii=False, indent=1) + ';\n')
    print(f'{len(beats)} beats, {sum(b["dur"] for b in beats):.1f} s -> {a.out}')

if __name__ == '__main__':
    main()
