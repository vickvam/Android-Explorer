"""Viewer checks on a fresh guest emulator. Never print screen text or identifiers."""
import re
import subprocess
import guest as g
import catalog as c

labels = ('Apply|This year|This month|This week|Over 20 minutes|Under 4 minutes|'
          'Less than 4 minutes|4–20 minutes|Over 20 min|Under 4 min|'
          'Long (over 20 minutes)|Short (under 4 minutes)|Search channel|'
          'Explore|Playback in feeds|App language|Language|Languages|'
          'Remind me to take a break|Remind me when it’s bedtime|'
          'Accessibility player|Hide player controls|Off|Always on|Wi-Fi only|'
          'Restricted Mode|No results|Try different keywords|Search this channel|'
          'After 3 seconds|After 5 seconds|After 10 seconds|After 30 seconds|'
          'Never|Default|English|English (United States)|1.5x|1.5|'
          'Show transcript|Chapters|Sound|View sound|Sound page').split('|')
g.NAMES.extend(labels)
g.ACTIONS.update(labels)
g.ACTIONS.update(['Upload date','Duration','Search filter','Search filters','More options'])
guard=c.GUARD | {'Ad','Sponsored','Skip ad','Sign in to confirm'}
read=c.read

def vals():
    return [v.casefold() for n in g.screen for v in g.values(n)]

def enter(query,tag):
    if not g.foreground() or not any(n.get('class','').endswith('EditText') and
            n.get('focused')=='true' for n in g.screen):
        g.report(tag,'no focused input')
        return set()
    g.sh('input','text',query)
    g.sh('input','keyevent',66)
    return read(tag,5)

def search(query):
    g.start()
    state=read('stable',3)
    if state&guard or not g.tap('Search',lambda x,y:y<.25):return set()
    state=read('search-input')
    if state&guard:return set()
    return enter(query,'query-result')

def empty():
    state=search('qzxvjknpwmtrzqxx581049273')
    if not state or state&guard:return
    read('empty-check',5)
    g.report('query-present',any('qzxvjknp' in t for t in vals()))
    g.report('rendered-message-count',sum(len(t)>10 for t in vals()))
    for marker in ('no results','no videos found','no matches','no matching','try a different','try different','found for','try using','try other','couldn’t find','did not match','check the spelling','check your spelling',
                   'try searching','fewer keywords','did you mean','showing results'):
        if any(marker in v for v in vals()):g.report('empty-marker',marker)

def row_target(field):
    label=next((g.point(n) for n in g.screen if field in g.values(n) and g.point(n)),None)
    if not label:return None
    x,y=label
    choices=[]
    for n in g.screen:
        pos=g.point(n)
        if not pos or abs(pos[1]-y)>.018*g.h:continue
        if pos[0]<=x or n.get('enabled')!='true':continue
        if n.get('clickable')=='true' or n.get('class','').endswith('Spinner'):
            choices.append(pos)
    return max(choices) if choices else (int(.68*g.w),y)

def filter_choice(field,choices):
    target=row_target(field)
    if not target or not g.foreground():return set(),False
    g.sh('input','tap',*target)
    state=read(field+'-options')
    for key in choices:
        for n in g.screen:
            if not any(key.casefold()==v.casefold() for v in g.values(n)):continue
            if not g.point(n) or not g.foreground():continue
            g.report('choosing',key)
            g.sh('input','tap',*g.point(n))
            state=read(field+'-selected')
            return state,'Apply' in state and any(key.casefold() in v for v in vals())
    if 'Apply' not in state:state=g.back('close-list')
    return state,False

def card_stats():
    for t in set(vals()):
        if 'view' not in t and 'ago' not in t:continue
        age=re.search(r'(\d+) (second|minute|hour|day|week|month|year)s? ago',t)
        length=re.findall(r'(\d+) (hour|minute|second)s?(?! ago)',t)
        if age or length:g.report('card age',age.groups() if age else None,'duration',length[:3])

def filters():
    state=search('nasa%searth')
    if not state or state&guard:return
    before=g.identity()
    if not (g.tap('Search filters') or g.tap('More options',lambda x,y:x>.8 and y<.15)):return
    state=read('options')
    if 'Search filters' in state and 'Apply' not in state and g.tap('Search filters'):
        state=read('filter-open')
    if not {'Duration','Apply','Upload date'}<=state:return
    applied=[]
    for field,choices in [('Upload date',['This year','This month','This week']),
                          ('Duration',['Over 20 minutes','Over 20 min','Long (over 20 minutes)',
                          'Under 4 minutes','Under 4 min','Less than 4 minutes','Short (under 4 minutes)'])]:
        if not {'Apply','Upload date','Duration'}<=state:return
        state,confirmed=filter_choice(field,choices)
        g.report(field,'selection visible',confirmed)
        if confirmed:applied.append(field)
    if not applied:
        g.report('no verified change')
        return
    if 'Apply' in state and g.tap('Apply'):
        state=read('filter-applied',6)
        g.report('new long labels',len(g.identity()-before))
        for page in range(2):
            g.report('duration labels seconds',[60*int(m[1])+int(m[2]) for t in vals()
                if (m:=re.fullmatch(r'(\d+):(\d\d)',t))][:8])
            g.report('age markers',[k for k in ['day ago','days ago','weeks ago','months ago','years ago'] if any(k in v for v in vals())])
            card_stats()
            if not page and state and not state&guard:
                g.swipe()
                state=read('filtered-next')

def channel():
    g.sh('am','force-stop',g.APP)
    g.sh('am','start','-W','-a','android.intent.action.VIEW','-d','https://www.youtube.com/@NASA','-p',g.APP)
    state=read('public-channel',6)
    if not any('nasa' in v for v in vals()) or state&guard:return
    prev=g.identity()
    for name in ['Videos','Popular','Oldest','Latest']:
        if name not in state or not g.tap(name,lambda x,y:.06<y<.88):continue
        state=read('sort-'+name,4)
        if not state or state&guard:return
        labels_now=g.identity()
        if name!='Videos':g.report('changed labels',len(labels_now-prev))
        prev=labels_now
        g.report('sort-selected',[k for k in ['Latest','Oldest','Popular'] if any(
            any(k==v or v.startswith(k+', selected') for v in g.values(n)) and
            (n.get('selected')=='true' or n.get('checked')=='true' or any(', selected' in v for v in g.values(n))) for n in g.screen)])
    if any(g.tap(k,lambda x,y:y<.25) for k in ['Search channel','Search this channel','Search']):
        state=read('channel-search')
        if state and not state&guard:
            enter('mars','channel-mars')
            g.report('result-markers',[(k,sum(k in v for v in vals())) for k in ['nasa','mars']])

def settings():
    g.start()
    read('settled')
    if not g.tap('You',lambda x,y:y>.72):return
    read('profile')
    if not g.tap('Settings',lambda x,y:y<.27):return
    state=read('categories')
    for page,options in [('General',['Playback in feeds','App language','Language']),
                         ('Time management',['Remind me to take a break']),
                         ('Accessibility',['Hide player controls'])]:
        if page not in state or not g.tap(page):continue
        state=read('inspect-'+page)
        for label in ['Restricted Mode','Accessibility player','Hide player controls','Remind me to take a break']:
            for n in g.screen:
                if label in g.values(n):g.report(label,'enabled',n.get('enabled')=='true','checked',n.get('checked')=='true')
        if page=='Accessibility' and 'Accessibility player' in state and 'Hide player controls' in state:
            # Only change the local preference on this ephemeral emulator if disabled.
            if any('Hide player controls' in g.values(n) and n.get('enabled')=='false' for n in g.screen):
                n=next((n for n in g.screen if 'Accessibility player' in g.values(n) and g.point(n)),None)
                if n is not None and g.foreground():
                    g.sh('input','tap',*g.point(n))
                    state=read('local-controls')
        for option in options:
            if option not in state or not g.tap(option):continue
            dialog=read('opened-'+option)
            if 'Settings' in dialog and 'General' in dialog:break
            if not g.foreground():
                g.report('outside-app',option)
                return
            state=g.back('dismiss')
            if 'General' in state and 'Settings' in state:break
        if 'General' not in state or 'Settings' not in state:state=g.back('categories-return')

def discover():
    g.start()
    state=read('home-ready')
    if 'Explore' in state and g.tap('Explore',lambda x,y:y<.32):read('explore-menu')

def player():
    g.sh('am','force-stop',g.APP)
    g.sh('am','start','-a','android.intent.action.VIEW','-d','https://www.youtube.com/watch?v=aqz-KE-bpKQ','-p',g.APP)
    state=read('watch',9)
    g.sample('watch')
    if not state or state&guard or 'PLAYING' not in g.media()[0]:return
    for key in ['MEDIA_PAUSE','MEDIA_PLAY']:
        if not g.foreground():return
        g.sh('input','keyevent','KEYCODE_'+key)
        read(key)
        g.sample(key)
    if not g.foreground():return
    g.sh('input','keyevent','KEYCODE_HOME')
    g.sample('background')
    g.report('youtube-pinned',any(g.APP in line and 'mode=pinned' in line for line in
            g.sh('dumpsys','activity','activities').splitlines()))

def preferences():
    """Inspect guest dialogs, including Android's external language chooser."""
    g.NAMES.extend(['Preferred languages','System default','English (US)','Indonesian',
                    'Reminder frequency','Hours','Minutes','OK','Set','Bedtime reminder',
                    'Remind me when it’s bedtime',"Remind me when it's bedtime",
                    'Remind me when it is bedtime','Start time','End time','Done'])
    g.ACTIONS.update(['Languages','App language','Preferred languages'])
    g.start()
    read('settled')
    if not g.tap('You',lambda x,y:y>.72):return
    read('profile')
    if not g.tap('Settings',lambda x,y:y<.27):return
    state=read('categories')
    for page in ('Time management','Playback','General','Languages'):
        if page not in state or not g.tap(page):continue
        state=read('prefs-'+page)
        for i in range(2):
            for fragment in ['in feeds','in-feed','previews','restricted mode','restricted by',
                             'bedtime','take a break','language','time limit']:
                matches=[n for n in g.screen if any(fragment in v.lower() for v in g.values(n))]
                if matches:g.report('preference',fragment,'present',len(matches),'enabled',
                                    any(n.get('enabled')=='true' for n in matches))
            if page not in ('General','Playback') or i:break
            if 'Playback in feeds' in state:break
            g.swipe()
            state=read('scroll-'+page)
        for choice in ('Remind me to take a break','Playback in feeds','App language','Preferred languages'):
            if choice not in state or not g.tap(choice):continue
            dialog=read('dialog-'+choice)
            if not g.foreground():
                if choice=='App language':
                    from xml.etree import ElementTree as ET
                    try:
                        root=ET.fromstring(g.adb('exec-out','cat','/sdcard/view.xml'))
                    except ET.ParseError:return
                    names={s.lower() for n in root.iter('node') if n.get('package')=='com.android.settings' for s in g.values(n)}
                    g.report('system languages',[k for k in ('app language','system default','english','english (united states)','indonesia','deutsch','español','français','suggested','all languages') if any(k in v for v in names)])
                return
            g.report('dialog details','pickers',sum(n.get('class','').endswith('NumberPicker') for n in g.screen),
                     'numeric values',sum(t.isdigit() for t in vals()))
            state=g.back('cancel-dialog')
            if 'Settings' in state and 'General' in state:break
        if 'Settings' not in state or 'General' not in state:state=g.back('return-settings')

def run():
    g.w,g.h=map(int,re.findall(r'(\d+)x(\d+)',g.sh('wm','size'))[-1])
    import sys
    tasks=[filters,empty] if '--search-only' in sys.argv else [filters,empty,channel,settings,discover,player,g.shorts]
    if '--settings-only' in sys.argv:tasks=[preferences]
    for task in tasks:
        g.report('begin',task.__name__)
        try:task()
        except (ValueError,subprocess.SubprocessError) as exc:g.report('failed',task.__name__,type(exc).__name__)
    g.sh('am','force-stop',g.APP)

if __name__=='__main__':run()
