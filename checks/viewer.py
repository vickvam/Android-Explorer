"""Guest viewer checks. Never print UI dumps, IDs, titles, account names or URLs."""
import re
import subprocess
import time
from xml.etree import ElementTree as ET
import guest as g
import catalog as c

EXTRA = """Languages|Preferred languages|App language|System default|All languages|English|Indonesian|Indonesia|English (United States)|Suggested|Remind me when it's bedtime|Remind me when it’s bedtime|Remind me to take a break|Reminder frequency|Start time|End time|Done|OK|Hours|Minutes|When watching|Pause watch history|Explore YouTube|Explore|Gaming|Sports|Shopping|News|Trending|Music|Channels|Popular|Oldest|Latest|Search this channel|Search channel|Show transcript|Chapters|Sound|View sound|Playback speed|Normal|1.5x|1.5|Restricted Mode|No results|No results found|Try different keywords|Check your spelling|Go to channel|View channel|Audio track|English (original)|Auto-translate|Auto-generated|Settings|More settings|Subtitles/CC|Remind me at bedtime|Bedtime reminder|Turn on reminders|Break reminder|Break frequency|Turn on Incognito""".split('|')
g.NAMES.extend(EXTRA)
g.ACTIONS.update(('Languages','App language','Explore','Explore YouTube','Search this channel',
                  'Search channel','Latest','Oldest','Popular','Show transcript','Chapters',
                  'Playback speed','1.5x','1.5','Audio track','Subtitles/CC','Go to channel',
                  'View channel','Sound','View sound'))

class StopRoute(Exception):
    pass

def strings():
    return {v.casefold() for n in g.screen for v in g.values(n)}

def inspect(tag,delay=1.4):
    state=g.snapshot(tag,delay)
    if not g.screen and tag=='fresh-home':
        g.report('fresh-home unreadable')
    titles=strings()
    if state & c.GUARD or any('not a bot' in t or 'sign in to confirm' in t for t in titles):
        g.report(tag,'verification required')
        raise StopRoute
    if state & {'Sponsored','Skip ad','Ad'}:
        g.report(tag,'ad on screen')
        raise StopRoute
    return state

def foreground_check():
    """Handle an emulator lock screen or a recognized system prompt once."""
    window=g.sh('dumpsys','window')
    focus=next((s for s in window.splitlines() if 'mCurrentFocus=' in s),'')
    for package in [g.APP,'com.android.systemui','com.android.permissioncontroller',
                    'com.google.android.permissioncontroller','com.android.launcher',
                    'com.google.android.apps.nexuslauncher','com.google.android.gms','com.android.settings']:
        if package in focus:g.report('focus-owner',package)
    g.report('focus flags',[k for k in ('Application Error','Not Responding','Keyguard','Splash Screen','PopupWindow','null') if k in focus])
    if g.APP in focus and 'Not Responding' not in focus:return
    g.sh('uiautomator','dump','/sdcard/view.xml')
    root=ET.fromstring(g.adb('exec-out','cat','/sdcard/view.xml'))
    nodes=list(root.iter('node'))
    if any(n.get('package')==g.APP and any('sign in to confirm' in t.lower() for t in g.values(n)) for n in nodes):
        raise StopRoute
    for n in nodes:
        pkg=n.get('package')
        ident=n.get('resource-id','').split('/')[-1]
        if ((pkg=='android' and ident=='aerr_wait' and 'Wait' in g.values(n))
                or (pkg in ('com.android.permissioncontroller','com.google.android.permissioncontroller')
                    and ident=='permission_deny_button' and any('notifications' in v.lower() and 'youtube' in v.lower() for node in nodes for v in g.values(node)))):
            if g.point(n):
                g.report('system dialog',ident)
                g.sh('input','tap',*g.point(n))
                time.sleep(4)
                return
    if 'com.android.systemui' in focus:
        g.sh('wm','dismiss-keyguard')
        time.sleep(2)

def home():
    g.sh('am','force-stop',g.APP)
    g.sh('monkey','-p',g.APP,'-c','android.intent.category.LAUNCHER','1')
    time.sleep(7)
    foreground_check()
    state=inspect('fresh-home',3)
    if not g.screen:
        foreground_check()
        state=inspect('settled-home',5)
    return state

def back(tag):
    if not g.foreground():raise StopRoute
    g.sh('input','keyevent',4)
    return inspect(tag)

def control(pattern,zone=lambda x,y:True):
    for n in g.screen:
        xy=g.point(n)
        if (xy and zone(xy[0]/g.w,xy[1]/g.h) and n.get('enabled')=='true'
                and any(re.fullmatch(pattern,v,re.I) for v in g.values(n))):
            return n

def hit(n):
    if n is None or not g.point(n) or not g.foreground():return False
    g.sh('input','tap',*g.point(n))
    return True

def settings():
    home()
    if not g.tap('You',lambda x,y:y>.72):raise StopRoute
    inspect('guest')
    if not g.tap('Settings',lambda x,y:y<.25):raise StopRoute
    return inspect('settings')

def timers():
    settings()
    if not g.tap('Time management'):return
    inspect('timers')
    for kind,pattern in [('bedtime',r'Remind me (?:when it.s |at )bedtime.*|Bedtime reminder.*'),
                         ('break',r'Remind me to take a break.*|Break reminder.*')]:
        n=control(pattern)
        if not hit(n):
            g.report(kind,'not detected')
            continue
        state=inspect(kind+'-dialog')
        labels=strings()
        g.report(kind,'clock labels',sum(bool(re.search(r'\d+:\d\d',s)) for s in labels),
                 'numbers',sum(s.isdigit() for s in labels),
                 'pickers',sum('Picker' in x.get('class','') for x in g.screen),
                 'markers',[k for k in ('frequency','start time','end time','bedtime','minutes','hours','cancel','done','every','reminder') if any(k in s for s in labels)])
        if 'Time management' not in state:back(kind+'-cancel')

def language():
    state=settings()
    if 'Languages' in state and g.tap('Languages'):
        state=inspect('languages')
    elif g.tap('General'):
        state=inspect('general')
    if 'App language' in state and g.tap('App language'):
        inspect('language-route')
    else:
        g.report('open system app language directly')
        g.sh('am','start','-W','-a','android.settings.APP_LOCALE_SETTINGS','-d','package:'+g.APP)
        time.sleep(2)
    g.sh('uiautomator','dump','/sdcard/view.xml')
    root=ET.fromstring(g.adb('exec-out','cat','/sdcard/view.xml'))
    texts={v.casefold() for n in root.iter('node') if n.get('package') in
           ('com.android.settings',g.APP) for v in g.values(n)}
    g.report('language-picker',sorted(k for k in ['youtube','app language','system default',
        'english','indonesia','deutsch','español','français','italiano','afrikaans','suggested',
        'all languages','use system language','languages'] if any(k in v for v in texts)))

def restricted():
    home()
    if g.tap('Search',lambda x,y:y<.25):
        inspect('baseline-input')
        query('nasa','baseline-search')
    settings()
    if not g.tap('General'):return
    inspect('general-controls')
    g.report('mode diagnostics',[(n.get('checkable'),n.get('checked'),n.get('enabled')) for n in g.screen if any('restricted mode' in v.lower() for v in g.values(n))])
    n=control('Restricted Mode.*')
    if n is None:return
    g.report('restricted control enabled',n.get('enabled')=='true')
    def switches():
        return [item.get('checked')=='true' for item in g.screen if item.get('checkable')=='true'
                and g.point(item) and abs(g.point(item)[1]-g.point(n)[1])<.04*g.h]
    initial=switches()
    g.report("mode switches",initial)
    if initial!=[False] or not hit(n):return
    inspect('restricted-test')
    g.report('guest-only restricted',initial,switches())
    if switches()==[True]:
        home()
        if g.tap('Search',lambda x,y:y<.25):
            inspect('restricted-input')
            query('nasa','restricted-search')
        settings()
        if not g.tap('General'):return
        inspect('check-restricted')
    if switches()==[True] and hit(control('Restricted Mode.*')):
        inspect('restricted-restored')
        g.report('restored',switches()==initial)

def explore():
    home()
    inspect('home-controls',4)
    n=control(r'Explore(?: YouTube| menu|, button)?|Open Explore(?: menu)?',lambda x,y:x<.38 and y<.36)
    if n is None:
        n=next((n for n in g.screen if 'explore' in n.get('resource-id','').lower() and
                g.point(n) and g.point(n)[1]<.36*g.h and g.point(n)[0]<.38*g.w),None)
    if hit(n):inspect('explore-drawer')
    else:g.report('explore control not detected')

def query(term,tag):
    if not any(n.get('class','').endswith('EditText') and n.get('focused')=='true' for n in g.screen) or not g.foreground():return
    g.sh('input','text',term)
    g.sh('input','keyevent',66)
    inspect(tag,10)
    labels=strings()
    g.report(tag,'markers',[k for k in ['no results','no videos found','did not match',
        'different keywords','check your spelling','no matches','try searching','no videos',
        'no matching','no content','couldn’t find','showing results','nasa','mars'] if any(k in t for t in labels)])
    g.report(tag,'cards',sum(' views' in t for t in labels),
             'NASA and Mars',sum('nasa' in t and 'mars' in t for t in labels))

def no_results():
    home()
    if g.tap('Search',lambda x,y:y<.25):
        inspect('empty-input')
        query('9qzrvbxqj73kvqp2nz54wqx6vf87j34vwx99','empty-result')
        import remaining
        inspect('settled-results',8)
        if not g.tap('More options',lambda x,y:y<.18):return
        inspect('empty-options')
        if not g.tap('Search filters'):return
        state=inspect('empty-filter')
        if 'Upload date' not in state:return
        state,selected=remaining.filter_choice('Upload date',['Last hour','Today'])
        g.report('filter confirmed',selected)
        if selected and 'Apply' in state and g.tap('Apply'):
            for delay in (6,12):
                inspect('filtered-results',delay)
                g.report('empty notice',any(any(k in v for k in
                    ['no results','no videos','different keywords','did not match','no matches','try searching','no content']) for v in strings()))

def route(path,tag):
    g.sh('am','force-stop',g.APP)
    g.sh('am','start','-W','-a','android.intent.action.VIEW','-d','https://www.youtube.com/'+path,'-p',g.APP)
    return inspect(tag,8)

def channel():
    state=route('@NASA','channel')
    if not any('nasa' in v for v in strings()):return
    for label in ['Videos','Popular','Oldest','Latest']:
        if not hit(control(label+r'(?:,.*)?',lambda x,y:.06<y<.90)):continue
        before=g.identity()
        state=inspect('order-'+label,4)
        g.report('order',label,'new labels',len(g.identity()-before),'ages',
                 sorted({k for k in ['hours ago','days ago','months ago','years ago']
                         if any(k in v for v in strings())}))
def player():
    state=route('watch?v=jNQXAC9IVRw','video')
    g.sample('initial')
    if 'PLAYING' not in g.media()[0] or not g.foreground():return
    # Only touch the player after the app actually starts playback.
    for label in ('Pause','Play'):
        if not g.foreground():return
        if control(label) is None:
            g.sh('input','tap',g.w//2,int(g.h*.16))
            inspect('overlay',.2)
        if not hit(control(label,lambda x,y:y<.45)):
            g.report('missing',label)
            break
        g.sample(label)
        inspect('after-'+label,.2)
    if g.media()[0]!='PLAYING':return
    first=g.identity()
    time.sleep(22)
    inspect('autoplay')
    g.report('autoplay changed labels',len(first-g.identity()),g.media())
    for menu in ['Quality.*','Subtitles/CC.*|Captions.*','Audio track.*']:
        if not g.foreground():return
        if control('Settings',lambda x,y:y<.4) is None:
            g.sh('input','tap',g.w//2,int(g.h*.16))
            inspect('player-menu',.2)
        if not hit(control('Settings',lambda x,y:y<.4)):break
        inspect('options')
        if hit(control(menu)):
            inspect('choices-'+menu)
            if 'Quality' in menu:
                def resolution():
                    return sorted({m for v in strings() for m in re.findall(r'\b(?:144|240|360|480|720|1080|1440|2160)p\b',v)})
                g.report('normal network',resolution())
                back('quality-close')
                try:
                    if 'OK' in g.adb('emu','network','speed','edge').decode():
                        time.sleep(12)
                        inspect('slow-network')
                        if g.foreground() and g.media()[0]=='PLAYING':
                            g.sh('input','tap',g.w//2,int(g.h*.16))
                            inspect('slow-controls',.2)
                            if hit(control('Settings',lambda x,y:y<.4)):
                                inspect('slow-options')
                                g.report('limited network',resolution())
                                back('normal-controls')
                finally:
                    g.adb('emu','network','speed','full')
            elif 'Audio' in menu and hit(control('Spanish|French|Indonesian')):
                inspect('alternate-track')
            elif 'Subtitles' in menu and hit(control('Auto-translate')):
                inspect('translations')
                if hit(control('Indonesian')):inspect('translated-cc')
            else:back('return-player')
        else:back('close-options')
    if hit(control('Comments.*')):
        inspect('comments-panel')
        if hit(control('Translate to English')):
            inspect('comment-translation')
            g.report('show original',control('Show original') is not None)
        back('close-comments')
    if hit(control('Description|Show more')):
        inspect('description')
        if not control('Show transcript'):
            g.swipe()
            inspect('description-more')
        if hit(control('Show transcript')):
            inspect('transcript')
            if hit(control(r'0:[1-5]\d')):
                g.sample('transcript-jump')

def voice():
    home()
    if not g.tap('Search',lambda x,y:y<.25):return
    inspect('voice-input')
    if not hit(control('Search with your voice|Voice search|Search by voice')):
        g.report('voice control absent')
        return
    time.sleep(2)
    g.sh('uiautomator','dump','/sdcard/voice.xml')
    nodes=list(ET.fromstring(g.adb('exec-out','cat','/sdcard/voice.xml')).iter('node'))
    prompt=[v.lower() for n in nodes if n.get('package','').endswith('.permissioncontroller') for v in g.values(n)]
    g.report('voice permission dialog',any('record audio' in v or 'microphone' in v for v in prompt),
             'one time option',any('only this time' in v for v in prompt))
    if not prompt:inspect('voice-response')

def shorts():
    home()
    if not g.tap('Shorts',lambda x,y:y>.72):return
    state=inspect('shorts',7)
    if 'Video unavailable' in state or 'PLAYING' not in g.media()[0]:return
    first=g.identity()
    g.swipe()
    inspect('next-short',4)
    second=g.identity()
    g.swipe(False)
    inspect('previous-short',4)
    g.report('restored labels',len((first-second)&g.identity()))
    if g.tap('View sound') or g.tap('Sound'):
        inspect('sound-page')
        back('back-to-short')
    if hit(control('View channel|Go to channel|@[A-Za-z0-9_.-]+',lambda x,y:y>.50 and x<.65)):
        inspect('short-channel',5)
        back('short-return')

if __name__=='__main__':
    g.w,g.h=map(int,re.findall(r'(\d+)x(\d+)',g.sh('wm','size'))[-1])
    g.sh('input','keyevent','KEYCODE_WAKEUP')
    g.sh('wm','dismiss-keyguard')
    g.sh('settings','put','system','screen_off_timeout','1800000')
    g.sh('input','keyevent','KEYCODE_HOME')
    time.sleep(4)
    for task in (restricted,timers,no_results,voice):
        g.report('begin',task.__name__)
        try:task()
        except (StopRoute,ValueError,subprocess.SubprocessError,ET.ParseError) as exc:
            g.report('stopped',task.__name__,type(exc).__name__)
    g.sh('am','force-stop',g.APP)
