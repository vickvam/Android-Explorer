"""Read-only guest probes. Log only fixed UI categories and measurements."""
import hashlib
import re
import subprocess
import time
from xml.etree import ElementTree as ET

APP = 'com.google.android.youtube'
NAMES = '''Home|Shorts|You|Subscriptions|Search|Search YouTube|Search with your voice|Back|Navigate up|Close|Cancel|Clear|Search filters|Filters|Sort by|Upload date|Duration|Type|Features|Apply|Videos|Channels|Playlists|All|Live|Recently uploaded|Unwatched|Sign in|Settings|General|Notifications|Time management|Playback|Captions|Accessibility|Video quality preferences|About|App version|Help|History|Downloads|Play|Pause|Replay|Full screen|Enter full screen|Exit full screen|Next video|Previous video|Comments|Top|Newest|Sort comments|Replies|Add a comment|Comments are turned off|Comments are disabled|Description|Show more|Show less|Share|Subscribe|Like|Dislike|Save|Remix|More options|More actions|Quality|Playback speed|Loop video|Additional settings|Audio track|Watch later|More videos|Related|Try again|Retry|No connection|Something went wrong|Connect to the internet|Video unavailable|This video is unavailable|Sign in to confirm|Sign in to confirm you’re not a bot|Sign in to confirm you're not a bot|Learn more|No results found|Try searching to get started|Allow|Not now|Skip ad|Sponsored|Ad|Accessibility player|Hide player controls|Appearance|Location|Double-tap to seek|Watch on TV|Open source licenses|NASA|nasa|NASA Earth|nasa earth|Me at the zoo'''.split('|')
NAMES += ['Relevance','View count','Rating','Upload date','Any time','Last hour','Today','This week','This month','This year','Video','Channel','Playlist','Movie','Under 4 minutes','Over 20 minutes','4K','HD','Creative Commons','360°','Subtitles/CC','Reset','Done','Search filter','Search filters','Filter','Sort by','Date uploaded','No videos available','Go to downloads','Try searching','Try again later','Check your connection','Video is unavailable','You’re offline','You are offline','An error occurred','No notifications yet','Manage notifications','Turn on notifications','Never miss a thing','Watch history','Get YouTube Premium','Incognito','Your videos','Your clips','Your data in YouTube','Account','Language','App language','Open source licenses','Audio','Data saving','Time watched','Data usage','Mobile networks','Wi-Fi','Higher picture quality','Auto','Data saver','Link with TV code','Remind me to take a break','Sleep timer','Help & feedback','Send feedback','Search history','Try experimental new features','Manage all history','Library','Sign in to YouTube','Choose a theme','Use device theme','Dark theme','Light theme','Dark','Light','United States','10 seconds','5 seconds','15 seconds','20 seconds','30 seconds','60 seconds']
ACTIONS = set('Appearance|Double-tap to seek|Search|Search filters|Filters|Videos|Channels|Shorts|You|Subscriptions|Settings|Accessibility|More options|More actions|Comments|Description|Full screen|Enter full screen|Play|Pause|Quality|Playback speed|Notifications|Time management|General|About|Video quality preferences|Playback|All|Show more|Navigate up|Close'.split('|'))
screen = []
w,h = 1080,1920
previous = None

def adb(*cmd,timeout=20):
    return subprocess.check_output(['adb',*map(str,cmd)],timeout=timeout,stderr=subprocess.DEVNULL)

def sh(*cmd):
    return adb('shell',*cmd).decode(errors='replace')

def report(*args):
    print('PROBE',*args,flush=True)

def foreground():
    focused=[line for line in sh('dumpsys','window').splitlines() if 'mCurrentFocus=' in line]
    if focused:
        if APP+'/' in focused[0]:
            return True
        # Android labels a focused popup with its window type, without an activity name.
        if 'PopupWindow' not in focused[0] or not screen:
            return False
        if any(n.get('package')!=APP for n in screen):
            return False
    return any(APP+'/' in line for line in sh('dumpsys','activity','activities').splitlines()
               if 'topResumedActivity=' in line)

def values(n):
    return [n.get(k,'').strip() for k in ('text','content-desc') if n.get(k,'').strip()]

def matches(name,v):
    if name.casefold()==v.casefold():
        return True
    if name in ('Comments','Description','Shorts','Search','Home','You','Subscriptions','More options'):
        return bool(re.fullmatch(re.escape(name)+r'(?:, (?:tab|button|selected|unselected|\d+ of \d+)|[ ,·]+[\d.,]+[kKmMbB]?)+',v,re.I))
    return False

def point(n):
    coords=list(map(int,re.findall(r'-?\d+',n.get('bounds',''))))
    if len(coords)==4:
        x,y,r,b=coords
        if 0<=x<r<=w and 0<=y<b<=h:
            return ((x+r)//2,(y+b)//2)

def snapshot(tag,delay=1.5):
    global screen,previous
    time.sleep(delay)
    screen=[]
    for _ in range(2):
        try:
            sh('rm','-f','/sdcard/view.xml')
            sh('uiautomator','dump','/sdcard/view.xml')
            root=ET.fromstring(adb('exec-out','cat','/sdcard/view.xml'))
            screen=[n for n in root.iter('node') if n.get('package')==APP and n.get('password')!='true']
            if screen: break
        except (subprocess.SubprocessError,ET.ParseError):
            pass
        time.sleep(1)
    if not screen:
        report(tag,'no readable UI','foreground',foreground())
        return set()
    texts={v for n in screen for v in values(n)}
    controls={x for x in NAMES if any(matches(x,v) for v in texts)}
    for name in ('Comments','Sign in to confirm','Something went wrong','Video unavailable','No connection','Search filters','Comments are turned off','Connect to the internet','No results found'):
        if any(v.lower().startswith(name.lower()) for v in texts):
            controls.add(name)
    for name in ['shorts','player','comment','search','filter','reel','error','watch','progress','loading','video','channel','description','ad_','engagement_panel','offline','retry','suggestion']:
        if any(name in n.get('resource-id','').split('/')[-1] for n in screen):
            controls.add('#'+name)
    pic=hashlib.sha256(adb('exec-out','screencap','-p')).digest()
    report(tag,'nodes',len(screen),'frameDiff',pic!=previous,'cards',sum(bool(re.search(r'\bviews?\b',t,re.I)) for t in texts),'UI',sorted(controls))
    previous=pic
    return controls

def tap(name,zone=None):
    if name not in ACTIONS: return False
    for n in screen:
        xy=point(n)
        if not xy or n.get('enabled')!='true' or n.get('checkable')=='true': continue
        if zone and not zone(xy[0]/w,xy[1]/h): continue
        if not any(matches(name,v) or (name=='Comments' and re.fullmatch(r'(?:View |Open )?comments(?:[ ,·]+[\d.,]+[KMB]?)?',v,re.I)) for v in values(n)): continue
        if not foreground():
            report('focus unavailable',name)
            return False
        report('tap',name)
        sh('input','tap',*xy)
        return True
    report('missing',name)
    return False

def back(tag):
    if foreground():sh('input','keyevent',4)
    return snapshot(tag)

def start():
    sh('am','force-stop',APP)
    sh('monkey','-p',APP,'-c','android.intent.category.LAUNCHER','1')
    return snapshot('home',6)

def swipe(up=True):
    if not foreground():return
    a,b=(.74,.27) if up else (.27,.74)
    sh('input','swipe',w//2,int(h*a),w//2,int(h*b),330)

def media():
    raw=sh('dumpsys','media_session')
    for line in raw.splitlines():
        if 'state=PlaybackState' in line:
            status=re.search(r'state=PlaybackState\s*\{state=([A-Za-z_0-9]+)',line)
            pos=re.search(r'position=(-?\d+)',line)
            speed=re.search(r'speed=([.\d-]+)',line)
            return (status[1] if status else '?',int(pos[1]) if pos else -1,speed[1] if speed else '?')
    return ('none',-1,'?')

def sample(tag):
    first=media()
    def frames():
        return [int(v) for v in re.findall(r'frames rendered\s*[:=]\s*(\d+)',sh('dumpsys','media.codec'),re.I)]
    a=frames()
    time.sleep(3)
    b=frames()
    report(tag,'media',first,media(),'decoded',a[:4],b[:4])

def search():
    start()
    def icon():
        return next((point(n) for n in screen if 'Search' in values(n) and point(n) and point(n)[1]<.28*h),None)
    for attempt in range(3):
        previous_icon=icon()
        snapshot('check-search-position',3)
        if not previous_icon or previous_icon!=icon():
            continue
        if not tap('Search',lambda x,y:y<.28):return
        state=snapshot('search-open',3)
        if 'Sign in to confirm' in state:return
        if any(n.get('class','').endswith('EditText') and n.get('focused')=='true' for n in screen) and foreground():
            break
        if 'Navigate up' in state:back('restore-home')
    else:
        report('no focused search field');return
    sh('input','text','nasa%searth')
    snapshot('type-query')
    if not foreground():return
    sh('input','keyevent',66)
    state=snapshot('results',8)
    if '#loading' in state:
        state=snapshot('results-settled',6)
    if screen and 'Sign in to confirm' not in state:
        before=identity()
        swipe()
        state=snapshot('results-before-filter')
        report('changed long labels after swipe',len(identity()-before))
        swipe(False)
        state=snapshot('results-top')
    if not screen or 'Sign in to confirm' in state:return
    if tap('Search filters') or tap('Filters') or tap('More options',lambda x,y:y<.15 and x>.8):
        opts=snapshot('search-options')
        if 'Search filters' in opts and 'Sort by' not in opts and tap('Search filters'):
            snapshot('filters')
        if 'Search filters' in opts and 'Sort by' not in opts and any(n.get('text')=='Cancel' for n in screen):
            report('filter dialog has cancel')
        state=back('after-options')
        if 'Search filters' in state and 'Home' not in state:
            state=back('after-popup')
    if 'Videos' in state and tap('Videos',lambda x,y:y<.35):
        state=snapshot('videos',3)
    if 'Channels' in state and tap('Channels',lambda x,y:y<.35):
        state=snapshot('channels',3)
    if 'All' in state and tap('All',lambda x,y:y<.35):
        state=snapshot('all-results',3)
    before={v for n in screen for v in values(n) if len(v)>30}
    swipe()
    snapshot('scroll-results')
    report('scroll new long labels',len({v for n in screen for v in values(n) if len(v)>30}-before))
    back('leave-search')

def comments():
    if tap('Comments'):
        state=snapshot('comments-panel',3)
        if state.intersection({'Top','Newest','Sort comments','Add a comment','#engagement_panel','Replies'}):
            swipe()
            snapshot('comments-scroll')
        back('close-comments')

def watch():
    sh('am','force-stop',APP)
    sh('am','start','-a','android.intent.action.VIEW','-d','https://www.youtube.com/watch?v=jNQXAC9IVRw','-p',APP)
    state=snapshot('watch',8)
    sample('watch')
    if not screen or state.intersection({'Sponsored','Skip ad','Ad','Sign in to confirm','Video unavailable'}): return
    if tap('Pause'):
        snapshot('pause')
        sample('paused')
        if tap('Play'):
            snapshot('resume')
            sample('resumed')
    comments()
    if tap('Description'):
        snapshot('description')
        back('description-back')
    if tap('Settings',lambda x,y:y<.45):
        opts=snapshot('player-settings')
        if 'Playback speed' in opts and tap('Playback speed'):
            snapshot('speeds')
            back('speed-back')
        back('player-back')

def identity():
    return {v for n in screen for v in values(n) if len(v)>20 or v.startswith('@')}

def shorts():
    start()
    if not tap('Shorts',lambda x,y:y>.72):return
    state=snapshot('shorts',7)
    sample('shorts')
    if not screen or 'Sign in to confirm' in state:return
    if not any(v in state for v in ['#reel','Remix','Dislike','Like','Comments','Share','#shorts']):
        report('shorts player controls unconfirmed')
    first=identity()
    swipe()
    snapshot('shorts-up',4)
    second=identity()
    swipe(False)
    snapshot('shorts-down',4)
    third=identity()
    report('shorts content counts',len(first),len(second),len(third),'unique second',len(second-first),'restored first',len((third&first)-second))
    comments()
    back('leave-shorts')

def guest():
    start()
    if tap('Subscriptions',lambda x,y:y>.72):
        snapshot('subscriptions-guest')
        back('subscriptions-back')
    if tap('Notifications',lambda x,y:y<.2):
        snapshot('notification-inbox')
        back('inbox-back')
    if tap('You',lambda x,y:y>.7):
        snapshot('guest-profile')
        if tap("Settings",lambda x,y:y<.25):
            snapshot("settings")
            for option in ("General","Accessibility","Time management","Playback","Watch on TV","Notifications","Video quality preferences","About"):
                if tap(option):
                    snapshot("category-"+option)
                    if option=='General':
                        for label in ('Appearance','Double-tap to seek'):
                            if tap(label):
                                snapshot('inspect-'+label)
                                current=back('general-back')
                                if 'General' not in current:break
                    back("settings-back")
            back("return-profile")
        swipe()
        snapshot('guest-profile-scroll')

if __name__=='__main__':
    w,h=map(int,re.findall(r'(\d+)x(\d+)',sh('wm','size'))[-1])
    import sys
    tasks=(search,) if '--search-only' in sys.argv else (search,guest) if '--menus-only' in sys.argv else (search,watch,shorts,guest)
    for action in tasks:
        try:action()
        except (subprocess.SubprocessError,ET.ParseError,ValueError) as exc:
            report(action.__name__,'interrupted',type(exc).__name__)
    sh('am','force-stop',APP)
