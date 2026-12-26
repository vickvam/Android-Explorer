"""Guest-only route checks. Do not print raw labels, links, or account information."""
import re
import subprocess
import guest as g

ROUTES = {
    'channel':'@NASA',
    'history':'feed/history',
    'later':'playlist?list=WL',
    'liked':'playlist?list=LL',
    'library':'feed/library',
    'playlists':'feed/playlists',
    'subscriptions':'feed/subscriptions',
    'explore':'feed/explore',
    'gaming':'gaming',
    'movies':'movies',
    'podcasts':'podcasts',
    'learning':'learning',
    'premium':'premium',
    'purchases':'paid_memberships',
    'downloads':'feed/downloads',
}
LABELS = '''NASA|@NASA|Posts|Community|Store|Streams|Featured|Latest|Popular|Oldest|Sort by|Channel details|More about this channel|Links|View channel|Search channel|Videos|For you|Create|Create a Short|Upload a video|Go live|Create a post|Post|Upload|Camera|Library|Your channel|Playlists|Watch later|Liked videos|Movies & TV|Movies|Gaming|Learning|Podcasts|Music|News|Sports|Shopping|Trending|Explore|Courses|Premium|YouTube Premium|Try it free|Get YouTube Premium|Purchases and memberships|Purchases|Memberships|Downloads|Download videos|Watch history|History|Sign in|Sign in to continue|Sign in to YouTube|Sign in to see your history|Switch account|Add account|Account|Private|Unavailable|Oops|Try again|Something went wrong|This page isn't available|This page isn’t available|Go back|Return to home|No videos|No internet connection|You're offline|You're signed out|Turn on history|Manage all history|Clear watch history|Subscriptions|You|More|More options|Help & feedback|Help|Send feedback|Captions|Connected apps|Privacy|Privacy policy|Terms of Service|Restricted Mode|Language|App language|Location|United States|Australia|Canada|India|Indonesia|United Kingdom|Japan|Germany|Data saving|Higher picture quality|Data saver|Auto|Wi-Fi|Mobile networks|Picture-in-picture|Ambient mode|Stable volume|Autoplay|Show in-feed previews|Playback in feeds|Always on|Wi-Fi only|Off|Hide player controls|Never|Use device settings|After 3 seconds|After 5 seconds|After 10 seconds|After 30 seconds|Search history|Continue|Not now'''.split('|')
g.NAMES.extend(LABELS)
g.ACTIONS.update(('Home','Playlists','Live','Posts','Latest','Popular','Oldest','Create','Location','Hide player controls','Playback in feeds','Help & feedback','Help','Account','More','History'))
GUARD={'Sign in to confirm','Sign in to confirm you’re not a bot',"Sign in to confirm you're not a bot"}

def read(tag,delay=2):
    state=g.snapshot(tag,delay)
    titles={s.lower() for n in g.screen for s in g.values(n)}
    markers=[]
    for fragment in ['sign in','unavailable','not available','not found','try again','offline','something went wrong','nasa','subscribers','create a channel','youtube premium','history is off','watch later','liked videos','no videos','playlists','memberships','purchases','no results','no downloads','data saver','higher picture quality','your library','you’re signed out','you are signed out','video quality','hide player controls','after 3 seconds']:
        if any(fragment in t for t in titles):markers.append(fragment)
    g.report(tag,'markers',markers)
    return state

def route(key):
    g.sh('am','force-stop',g.APP)
    result=g.sh('am','start','-W','-a','android.intent.action.VIEW','-d','https://www.youtube.com/'+ROUTES[key],'-p',g.APP)
    if 'Error:' in result:
        g.report(key,'no handler')
        return set()
    state=read(key,5)
    if not state or state&GUARD:return state
    if key=='channel' and any('nasa' in s.lower() for n in g.screen for s in g.values(n)):
        for label in ['Videos','Popular','Oldest','Shorts','Live','Playlists','Posts']:
            if label in state and g.tap(label,lambda x,y:.06<y<.83):
                state=read('channel-'+label)
                if not state or state&GUARD:break
    return state

def create():
    g.start()
    state=read('bottom-bar')
    if 'Create' in state and g.tap('Create',lambda x,y:.34<x<.66 and y>.75):
        read('creation-entry')
    else:g.report('creation-entry','no labeled create control')

def settings():
    g.start()
    read('settled')
    if not g.tap('You',lambda x,y:y>.72):return
    state=read('profile')
    if not g.tap('Settings',lambda x,y:y<.27):return
    state=read('categories')
    done=set()
    for page in range(3):
        for name,sub in [('General','Location'),('Accessibility','Hide player controls'),('Playback','Playback in feeds'),('Video quality preferences',None),('Account',None)]:
            if name in done or name not in state:continue
            if 'Settings' not in state or 'Navigate up' not in state:return
            if not g.tap(name):continue
            done.add(name)
            current=read('page-'+name)
            if not current or current&GUARD:return
            if sub and sub in current and g.tap(sub):
                read('dialog-'+sub)
                current=g.back('dismiss-'+sub)
                if 'Settings' in current and 'General' in current:state=current;continue
            state=g.back('back-'+name)
        if 'Settings' not in state or page==2:break
        g.swipe()
        state=read('list-scroll-'+str(page))
    if 'Help' in state and g.tap('Help'):read('help-entry')

def run():
    g.w,g.h=map(int,re.findall(r'(\d+)x(\d+)',g.sh('wm','size'))[-1])
    for name,action in [('create',create),('settings',settings)]+[(key,lambda key=key:route(key)) for key in ROUTES]:
        try:action()
        except (subprocess.SubprocessError,ValueError) as exc:g.report(name,'failed',type(exc).__name__)
    g.sh('am','force-stop',g.APP)

if __name__=='__main__':run()
