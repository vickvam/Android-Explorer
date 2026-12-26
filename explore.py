import html
import json
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path('results')
NAV = re.compile(r'^(home|beranda|menu|detail|details|rincian|informasi|info|tentang|about|help|bantuan|kategori|categories|favorit|favorites|galeri|gallery|faq|lihat semua|see all|profil|profile|daftar isi|riwayat|history|fitur|features|next|berikutnya|kembali|back)$', re.I)


def adb(*args):
    return subprocess.check_output(['adb', *map(str, args)], timeout=30,
                                   stderr=subprocess.DEVNULL)


def inspect(root, package):
    labels, actions, scroll = [], [], []
    for node in root.iter('node'):
        a = node.attrib
        if a.get('package') != package or a.get('password') == 'true':
            continue
        name = (a.get('text') or a.get('content-desc', '')).strip()
        if name:
            labels.append(name[:120])
        bounds = re.findall(r'-?\d+', a.get('bounds', ''))
        if len(bounds) != 4 or a.get('enabled') != 'true':
            continue
        l, t, r, b = map(int, bounds)
        if min(t, l) < 0 or r <= l or b <= t:
            continue
        x, y = (l+r)//2, (t+b)//2
        if a.get('scrollable') == 'true' and b-t > 150:
            d = (b-t)//4
            scroll.append(('scroll', 'swipe', x, y+d, x, y-d, 450))
        if (a.get('clickable') == 'true' and a.get('checkable') != 'true'
                and NAV.fullmatch(name) and a.get('class','').split('.')[-1]
                in ('Button', 'TextView', 'ImageButton', 'View')):
            actions.append((name, 'tap', x, y))
    return labels, actions + scroll[:1]


def capture(package):
    for _ in range(3):
        time.sleep(1)
        try:
            adb('shell', 'uiautomator', 'dump', '/sdcard/page.xml')
            root = ET.fromstring(adb('exec-out', 'cat', '/sdcard/page.xml'))
            if any(n.get('package') == package for n in root.iter('node')):
                return inspect(root, package)
        except (subprocess.SubprocessError, ET.ParseError):
            continue
    return None


def run(package, limit):
    OUT.mkdir(exist_ok=True)
    demo = package == 'com.android.settings'
    adb('shell', 'svc', 'wifi', 'disable')
    adb('shell', 'svc', 'data', 'disable')
    if demo:
        adb('shell', 'am', 'start', '-a', 'android.settings.SETTINGS')
    else:
        adb('shell', 'monkey', '-p', package, '-c', 'android.intent.category.LAUNCHER', '1')
    pages, history, used = {}, [], set()
    previous, via = 0, 'Buka'
    video = subprocess.Popen(['adb','shell','screenrecord','--time-limit','150',
                              '/sdcard/demo.mp4'], stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    try:
        for i in range(limit):
            screen = capture(package)
            if screen is None:
                break
            labels, actions = screen
            key = (tuple(labels), tuple(actions))
            if key not in pages:
                pages[key] = len(pages)+1
                (OUT/f'{pages[key]}.png').write_bytes(adb('exec-out','screencap','-p'))
            page = pages[key]
            history.append(dict(dari=previous, aksi=via, halaman=page, teks=labels))
            if i+1 == limit:
                break
            choices = [a for a in actions if (page,a) not in used
                       and (not demo or a[1]=='swipe')]
            if choices:
                action = choices[0]
                used.add((page,action))
                via, *command = action
            elif demo or page == 1 or via == 'Back' and previous == page:
                break
            else:
                via, command = 'Back', ['keyevent',4]
            previous = page
            adb('shell','input',*command)
    finally:
        subprocess.run(['adb','shell','pkill','-INT','screenrecord'],capture_output=True)
        try:
            video.wait(timeout=8)
        except subprocess.TimeoutExpired:
            video.kill()
        subprocess.run(['adb','pull','/sdcard/demo.mp4',str(OUT/'preview.mp4')],
                       capture_output=True)
    if not history:
        sys.exit('Halaman awal tidak terbaca. Periksa kompatibilitas APK.')
    (OUT/'alur.json').write_text(json.dumps(history, ensure_ascii=False, indent=2))
    title = f'{len(pages)} tampilan · {len(history)} langkah'
    cards = ''.join(f'<article><b>{h["dari"]} → {html.escape(h["aksi"])} → {h["halaman"]}</b>'
                    f'<a href="{h["halaman"]}.png"><img loading="lazy" src="{h["halaman"]}.png"></a></article>'
                    for h in history)
    (OUT/'index.html').write_text('<meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">'
        '<title>Android Explorer</title><style>body{font:16px system-ui;color:#123456;margin:5%;background:linear-gradient(#d2edff,white)}'
        'main{display:grid;gap:20px;grid-template-columns:repeat(auto-fit,minmax(min(100%,255px),1fr))}'
        'article{background:white;padding:16px;border-radius:18px}img{display:block;width:100%;margin-top:14px}</style>'
        f'Android Explorer<h1>{title}</h1><p>Ketuk gambar untuk memperbesar. Urutan mengikuti sesi uji.</p><main>{cards}</main>')


if __name__ == '__main__':
    run(sys.argv[1], min(100,max(1,int(sys.argv[2]))))
