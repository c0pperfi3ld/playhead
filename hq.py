
from masterlib import *

# It's the program that the runs as the main controller of the pc

store = [
    #['Automate (Forbidden)','_startup()'],
    #['Boot Stats',f'{LOCAL}\\stats.py'],
    ['Local IP', 'local_ip()'],
    #['Check Connection', 'check_alive()'],
    #['Export Templates',r"D:\Python\CompetitiveProgramming\Portable\UserFiles\Python\extractor.py"],
    #['Shutdown / Restart', 'turn_off()'],
    ['Temp Delete', 'import temp_del\ntemp_del.main()'],
    ['Screenshot','screenshot_browser()'],
    ['Good Times', 'rem_start()'],
    ['Video Cleanup','video_cleanup()'],
    ['Video Remover From Json','video_removal_from_json()'],
    ['Cleanup Logs','cleanupLogs(True)'], # have to schedule for next startup clean
    ['Youtube Shorts','youtube_shorts()'],
    #['Danger','FILE_MANAGER("C:/Users/miraj/Downloads").move_to_safe()'],
    #['🤑🤑🤑  ',f'{LOCAL}\\quotex_money_manager.py'],
    #['Code Vault','CODE_VAULT()'],
    ['Transfer Protocol','transfer_protocol()'],
    ['Keyword Search','keyword_searcher()'],
    ['[reverse] TEST ','_test()'],
    ['Next Video Guesser','next_video_guesser()'],
    ['Manual File Handler','manual_file_handler()'],
    ['Classify Downloads Folder','classifier()'],
    ['Process Terminator','process_terminator()'],
    ['Download Data Monitor','download_data_monitor()'],
    [f"{blinker("ToDo")}","todo_v2()"],
    ['Logs Browser','log_browser()'],
    [f'[{random_color()}]Journal','journal()'],
    [f"Disk Usage [reverse] {check_disk_usage('C:')[2]} ","_disk()"],
    ['Fifa Settings', "fifa()"],
    ['Py2Exe','os.startfile(\'py2exe.py\')'],
    ['Close Everything','os.startfile(\'close_all_windows.py\')'],
    ["Password Manager","os.startfile('password_manager.py')"],
    ["Get Rich Quick","os.startfile('money_heist.py')"],
    ['Game Stats', 'game_stats()'],
    ['[reverse] Show Running Threads ',"show_running_threads()"],
    ['Rich Colors','display_rich_colors()'],
    ['Row Nums','settings("row_nums")'],
    #[f'RuleBook','settings()']
    [f'Maintenance Mode [reverse] {readfile(f'{LOCAL}\\Vault\\settings.json')["maintenance_mode"]} ','settings("maintenance_mode")'],
    ['Reconnect','restart_connection()'],
    ['Kill Threads', 'kill_threads()'],
    #["NSFW","nsfw_flag()"],
    ["Toggle Capture",'toggleCapture()'],
    ["P+","os.startfile('p_manager.py')"],
    ['Restart','restart()'],
    ['[reverse] Exit ','sys.exit()']

]


global noCaptureWindow
noCaptureWindow = [False]
_seasonsMAX = 15
_episodesMAX = 50
"""
the smae as always
"""
@lru_cache
def _seasons():
    """Project Specific"""
    _nums = []
    _seasons = _seasonsMAX
    _episodes = _episodesMAX
    # S01E01
    # seasons 15
    # episode 50

    for i in range(1, _seasons + 1):
        for j in range(1, _episodes + 1):
            _string = 'S'
            _string = _string + '0' + str(i) if i < 10 else _string + str(i)
            _string += 'E'
            _string = _string + '0' + str(j) if j < 10 else _string + str(j)
            _nums.append(_string)
    return _nums

"""
The same as always
for another type of permutation [ . added ]
"""
@lru_cache
def _seasons_v2():
    """Project Specific"""
    _nums = []
    _seasons = _seasonsMAX
    _episodes = _episodesMAX
    # S01E01
    # seasons 15
    # episode 50

    for i in range(1, _seasons + 1):
        for j in range(1, _episodes + 1):
            _string = 'S'
            _string = _string + '0' + str(i) if i < 10 else _string + str(i)
            _string += '.E'
            _string = _string + '0' + str(j) if j < 10 else _string + str(j)
            _nums.append(_string)
    return _nums



"""Settings below the script"""
def settings(key):
    setFile0 = f'{LOCAL}\\Vault\\settings.json' # the pah to the file
    r = readfile(setFile0)
    if key == "maintenance_mode": r[key] = False if r[key] is True else True
    elif key == 'counter':
        """The total counter of the scrip show after the menu"""
        r[key] += 1
    elif key == 'row_nums':
        _row = prompt(f'Enter row nums [bright_red](Current rows = {_shortcut_("row_nums")})[/] >>> ',
                      "bright_cyan blink i b")
        ans = prompt_validator(_row, ['',' '])
        if ans: r[key] = int(_row)
        else:
            '''Something is wrong'''
            #settings("row_nums")
            pass
            '''Recursion'''
    write_json(setFile0, r)


def nsfw_flag():
    """
    The nsfw flag
    """
    __dick = readfile(all_file_paths["Settings"])
    __dick["nsfw"] = True if __dick["nsfw"] is False else False
    nsfw[0] = __dick["nsfw"]
    write_json(all_file_paths["Settings"], __dick)
    p(f'Toggled {nsfw}')

def _test():
    """
    start the testing ground file
    """
    a = f"{LOCAL}\\testing_ground.py"
    os.startfile(a)


def _disk():
    """
    check disk usage
    """
    _store = []
    within = 50
    l1 = check_disk_usage('C:')
    l2 = check_disk_usage('D:')
    _c = percent_calcualtor(l1[0],l1[1], within)
    _d = percent_calcualtor(l2[0],l2[1], within)
    #_store.append(list(l1))
    #_store.append(list(l2))
    try:
        l3 = check_disk_usage('E:')
        #_store.append(list(l3))
        _e = percent_calcualtor(l3[0],l3[1], within)
    except:
        pass

    #print(_store)
    nl()

    #head = ['TOAL','USED','FREE']
    cc = math.ceil(_c)
    dd = math.ceil(_d)
    try:
        ee = math.ceil(_e)
    except:
        pass

    recenter(terminal_size(),"🔷 SSD & HDD USAGE 🔷")
    nl()

    filled = LRED
    left = LGREEN
    print(f'{standard_distance}{filled}C:\t{bar*cc}{left}{bar*(within-cc)}\t{l1[2]}\tGB LEFT')
    print(f'{standard_distance}{filled}D:\t{bar*dd}{left}{bar*(within-dd)}\t{l2[2]}\tGB LEFT')
    try:
        print(f'{standard_distance}{filled}E:\t{bar*ee}{left}{bar*(within-ee)}\t{l3[2]}\tGB LEFT')
    except:
        pass


    #_store.insert(0,head)
    #print(_store)
    #ADVANCED_DISPLAY(4,head, num_toggle=False)
    #table_creator(_store, headers=head, space_before=2)

def _battery_():
    """just displays the battery percentage"""
    _string = ''
    x = get_battery_percentage()
    _left_time = battery_tree()[0]
    _limit = 20
    _calc = math.floor(percent_calcualtor(100, int(x), _limit))
    _string += f'[bright_green b]{_calc * bar}'
    _to_secs = f' {(_left_time/60):.2f} mins'
    _string += (f'[bright_red]'
                f'{(_limit - _calc)*bar} [bright_cyan reverse b i blink] {x}% [/]'
                f'{_to_secs if _left_time != -2 else ' [bright_yellow i b blink]Charging[/]'}')
    return _string

def cleanupLogs(startup_:False) -> None:
    """9-5-2025"""

    if startup_ is True:
        pp = PRINTER()
        """only changing the flag in the file"""
        __cleanFlag = readfile(all_file_paths['Settings'])

        # read the file and toggle the flag
        __cleanFlag['cleanup'] = True
        write_json(all_file_paths['Settings'], __cleanFlag)

        pp.call('Forced set the flag to true')
        pp.call('Scheduled cleaning for next startup ...')

    if startup_ is False:
        def timecodeCleaner() -> None:        
            """Cleans the timecode of the videos that has large stack"""
            pp = PRINTER()
            timecodes__ = all_file_paths['Backup'][2]
            videos__ = all_file_paths['Backup'][0]

            newFile = all_file_paths['Backup'][2]
            if not os.path.exists(newFile):
                write_json(newFile, {"":""}) # just create the file first
                pp.call('File was not present! created a new one.')
            """Shopuld be replaced by timecode.json"""

            initialFileSize = get_file_size(timecodes__)
            """Get inital file size"""
            videosData = [i[:-12] for i in readfile(videos__).values()]
            """Only names without Potplayer extension """
            timeDataOriginal = readfile(timecodes__) # the original with keys and values
            timeData = [i for i in timeDataOriginal.keys()] # only the names for draft

            garbage__ = 0
            present__ = 0

            newDick = {}

            for v in videosData:
                if v in timeData:
                    # it's genuine
                    tempVal = timeDataOriginal[v]
                    tempVal.sort(key = lambda x: x[1], reverse = True)
                    newDick[v] = tempVal[:2]
                    present__ += 1
                else:
                    garbage__ += 1
            
            oldLength__ = len(timeDataOriginal)
            newLength__ = len(newDick)
            diff__ = oldLength__ - newLength__

            #p(newDick)
            #pp.call(f'Reduced {diff__}')
            write_json(timecodes__, newDick)

            newFileSize = get_file_size(newFile)
            deltaSize = initialFileSize - newFileSize
            pert__ = newFileSize * 100 / initialFileSize
            p(pert__)


        def screenshotCleaner() -> None:
            
            pp = PRINTER()
            """Cleans the screenshots that are not needed necessarily"""
            videos__ = all_file_paths['Backup'][0] # the videos.json file
            videosList = [i[:-12] for i in readfile(videos__).values()] # extract only the filename

            """gahter the screenshot data"""
            ssPath = all_file_paths['Backup'][1] #the filename
            allSss = readfile(ssPath) # the screenshot filename and directory
            """Screenshot files record"""
            inListFormat = [[i,j] for i,j in allSss.items()] # convert into list of keys and values
            """Conver the dictionary into list"""

            screenshotFolder = all_file_paths['Last seen screenshot'] # directoru of the screenshot folder
            checkPreviousScreenshotDirSize = get_dir_size(screenshotFolder, 'mb')
            """Check current directory size to use later in the future, after deleting the unused"""

            #testFile = r'C:\Users\miraj\OneDrive\Desktop\fresh.json'
            """The test file before applying it to the real one, in case something goes wrong"""
            testFile = ssPath # but here assign it to the real ones

            """
            Filename.mp4 : screenshot name with dir
            if filename not in dick.keys() then remove it
                from the file as welll as the screenshot
            """
            cleaned = [] # the filtered list
            notFound = [] # the not found list that should be deleted afterwards

            for v in allSss.keys():
                """Take the screenshot and see if it's present in the logs or not, then create the dos and dont's"""
                if v in videosList: cleaned.append([v,allSss[v]])
                else: notFound.append([v,allSss[v]])

            pp.call('Phase 1 -> Gathering the essentials, seperating the found and not found ...')
            """The differnece in keys, to be printed later on"""
            diff_ = len(allSss) - len(cleaned)
            pp.call(F'Keys - Screenshots will be cleared {diff_} items','error')
            
            cleanDick = {i:j for i,j in cleaned} # make a dictionary
            pp.call('Phase 2 -> Writing screenshot logs to original file','highlight')
            write_json(testFile, cleanDick) # write to file


            """Proceed to deletion"""
            """The newDick is already written as a separate file, no need to delete the keys"""
            """Only delete the screenshot"""

            pp.call('Phase 3 -> Deleting the screenshot that are not included in the videos but in screenshot logs ...')
            
            __success = 0 # keep the counter
            # Actually this part is not necessary but doing it anyways
            for __n in notFound:
                __name = __n[1]
                try:
                    send2trash(__name)
                    pp.call(F'Deleted {shortener(__n[1])}')
                    __success += 1 
                except Exception as ex__:
                    pp.call(F'Could not delete {__name} for {ex__}, do it manually')


            """Reverse clean -> files already in iomages folder but no record on dictionary"""
            pp.call('Phase 4 -> Starting reverse cleaning ... , files are present in image directory but not in records ?!')

            __garbage = os.listdir(screenshotFolder) # list the screenshot folder

            for __g in __garbage:
                if __g[:-4] not in videosList:
                    add__ = screenshotFolder + '\\' + __g
                    send2trash(add__) # delete the file
                    """print the string"""
                    __string = f'Cleaning {__g[:-4]}'
                    __short = shortener(__string, 120)
                    pp.call(__short)
                    __success += 1

                else:
                    continue
                    #pp.call(f'Found {__g[:-4]}')


            nl(1)
            pp.call(f'Total deleted {__success} items')
            newDirSize = get_dir_size(all_file_paths['Last seen screenshot'],'mb')
            pp.call(f'Cleaned {checkPreviousScreenshotDirSize - newDirSize} Megabytes')
        
        

        def episodeSlicer() -> None:
            leftover__ = 5
            """
            The number to keep the episodes
            """
        
            """Keeps the last five episdoes of every tv series"""
            file0 = all_file_paths['Video Window Capture']
            """the main video record file"""
            __counter = [0,0]
            """to stay / to delete"""
            r__ = readfile(file0)
            length0 = len(r__) # length of the original video records file

            d__ = defaultdict(list) # the final array to write on the videos on

            # categorize the names by group ############################################################
            """first find the total number of episodes present in the dictionary"""
            for k,v in r__.items():
                """
                The pattern contains all he possible combinations of episode enumeration
                """
                _pattern = r"S\d{2}[\.]?E\d{2}" # using regex
                matches = [m for m in re.finditer(_pattern, v.upper())]

                if len(matches) != 0:
                    """if not a movie"""
                    for m__ in matches:
                        start__ = m__.start()

                        """only the start needed, to exclude the video category"""

                        d__[v[:start__]].append(v)
                        """append all the seasons and episodes"""
                        

            # Seperrate the need and no needs ############################################################
            """number of remaining videos"""
            
            """the name to group i.e. ==> Friends"""
            __iter = iter(d__.keys())


            onlyToBeDeleted = [] # keeps only the deleted records to delete later
            fresh__ = {} # seperares the to be kept videos

            while True:
                """
                have to show what are being deleted and what are being kept
                """
                try:
                    key__ = next(__iter)
                    # currently the keys are in numeric form 0,1,2,3 ...... X
                    """
                    get the value by gettting the next key one at a time
                    """

                    lengthKeys = len(d__[key__])
                    """get every seasons episodes number"""
                    fresh__[key__] = [] # make an empty array 
                    """initilize"""
                    if lengthKeys > leftover__:
                        """have to make two partitons"""
                        fresh__[key__].append(d__[key__][:-leftover__])
                        onlyToBeDeleted.extend(d__[key__][:-leftover__])
                        """the trash database"""
                        __counter[1] += len(d__[key__][:-leftover__])
                        # the remaining ones
                        fresh__[key__].append(d__[key__][-leftover__:])
                        __counter[0] += len(d__[key__][-leftover__:])
                    else:
                        # dump the remaining ones
                        fresh__[key__].append(d__[key__])
                        __counter[0] += len(d__[key__])
                except Exception as ex__:
                    p(ex__)
                    break


            # finally write to file ##################################################

            p(f'[bright_red i b]Count ==> {__counter}')
            p(len(onlyToBeDeleted))


            ord__ = OrderedDict()
            """the main array"""

            idx__ = 0
            tempIdx__ = 0
            p__ = yesno('Please validate to continue ==> ')
            if p__ is True:
                """file already read"""
                for k,v in r__.items():
                    if v in onlyToBeDeleted:
                        # do not append to the new dicionary
                        p(f'{standard_distance}','')
                        p(f'[bright_magenta i dim]{str(tempIdx__).zfill(3)} {v}')
                        tempIdx__ += 1
                    else:
                        p(f'{standard_distance}','')
                        p(f'[bright_green i b]{str(idx__).zfill(3)} {v}')
                        """
                        should be string
                        """
                        ord__[str(idx__)] = v
                        # the clean file
                        idx__ += 1

                nl()
                p2__ = yesno('Please validate to continue ==> ')
                if p2__ is True:
                    try:
                        """
                        Write the file
                        """
                        write_json(file0, ord__)
                        p('Disk write done !')
                    except Exception as ex__:
                        p(ex__)
                else:
                    p('Skipped !')


        pp = PRINTER()
        tick(5)
        __k = yesno('Do you want to clean the log files ==> ')
        if __k is True:
            """
            Every method is tested with revisions and free of bugs 👍
            """
            broom__ = {
                "Timecode Cleaner" : timecodeCleaner, # cleans the extra timecodes and keeps the latest 5ish
                "Screenshot Cleaner" : screenshotCleaner, # removes the unnecessary screenshots
                'Episode Slicer' : episodeSlicer # keeps the latest 5 episodes only and removes the rest
            }

            __id = 1

            for __k, __v in broom__.items() :
                pp.call(f'Stage ==> {__id}')
                p(f'{standard_distance}[i][bright_yellow]Initiating [bright_green b]{__k}[/i] ...')
                tick(5)
                __v()
                __id+=1


            """Set the flag to false"""
            pp.call('Set the flag to False')
            __cleanFlag = readfile(all_file_paths['Settings'])

            # read the file and toggle the flag
            __cleanFlag['cleanup'] = False
            write_json(all_file_paths['Settings'], __cleanFlag)
            

def show_running_threads():
    """Show the current running threads in memory , the usual approach"""
    #r = ROW_DECORATOR(thread_list(), cleanup=False)
    #r.display()
    nl()
    p(f'{standard_distance}[bright_yellow i b]Total [reverse blink] '
      f'{len([i for i in THREAD_HASH.values() if i[0] == True])} [/reverse blink] '
      f'threads running !!!')
    _idx = 1
    nl()
    for k,v in THREAD_HASH.items():
        __temp = []
        for i in v:
            __temp.append(i) if type(i) != deque else __temp.append(len(i))
        console.print(standard_distance, end = '')
        console.print(green_circle if __temp[0] is True else red_circle, end=' ')
        console.print(green_circle if __temp[1] is True else red_circle, end=' ')
        console.print(k)
        #p(f" {'\t'.join(map(str, __temp[2:]))}")
        _idx+=1



def logo_display() -> None:
    #header_color = readfile(f'{LOCAL}\\title_color.json')

    a = '[bright_yellow]'
    before_and_after_space = 2
    #nl(before_and_after_space)
    #STRING_BUILDER('BOOGEYMAN', realign=True, cus=None).processor()
    STRING_BUILDER('S H I N I G A M I', realign = True, blink = False,
                   cus = 'bright_cyan').processor()
    #for l in logo_elite: print(f'\t\t\t{a}{l}')
    #nl(before_and_after_space)

def input_getter():
    x = prompt(">>>\t")
    try:
        """ if int """
        x = int(x)
        exec(store[x][1])
        hold_on()
    except:
        if x == "" or x == " ":
            pass
        elif x in "...":
            sys.exit()
        elif 'll ' in x :
            _path = f'{LOCAL}\\Vault\\todo.json'
            _actual = ' '.join(x.split(' ')[1:]) # ll the main
            if 'video ' in _actual: # video
                # start from 6
                todo(_path, f'[magenta1 i b]{_actual[6:]} ')
            elif 'important ' in _actual: # very important
                # start from 10
                todo(_path, f'[bright_cyan i b reverse blink] {_actual[10:]} ')
            elif 'py ' in _actual:
                todo(_path, f'[bright_yellow i b]{_actual[3:]} ')
            else: todo(_path, _actual)
        else:

            # search online
            _f = f"{LOCAL}\\search.json"
            search_history = readfile(_f)
            result = search_engine(x) # the command
            search_history[str(datetime.now())] = [x,result]

            _search = search_history
            #print(_search)
            #print(result)

            write_json(_f,_search)

            hold_on()
            #writefile(search_history,result)

def todo_display(table_format = False):
    _path = f'{LOCAL}\\Vault\\todo.json'
    r = readfile(_path)
    r = sorted([[i,j] for i,j in r.items()], key=lambda x: int(x[0]))

    _store = []
    if not table_format:
        _st = ''
        if len(r) != 0:
            for k in r:
                _st += f'[bright_red i b]{k[0]} [bright_green]{k[1]}'
                if len(_st) < terminal_size():
                    _st = _st + ' '
                else:
                    _st = _st + ' '
                    _store.append(_st)
                    _st = ''
            p(


                Panel(
                    Align(''.join(_store), align='center'), title='[bright_yellow b i u o]TODO')


            )
        else:
            _st = '[bright_yellow b i]NO TASKS'
            #p(Align(_st, align='center'))
            console.rule(_st)
    else:
        return [i[1] for i in r]


def backup__() -> None:
    """The main backup creator of the script"""
    """
    MAkes backup of
        => video watched record
        => timecodes
        => screeshos
    """
    pp = PRINTER()
    _dirs = all_file_paths["Backup"]
    """Change he delay time more, intense backup is not necessary"""
    __time = 60 * 10 # 10 minutes
    while True:
        time.sleep(__time)
        for each_file in _dirs:
            foo_ = assistant(advancedBackup(each_file, dynamicAllocation = [0,5]))
            foo_.start()
            pp.call(str(backupLogs))
            backupLogs.clear()
            #pp.call(foo_)


def toggleCapture():
    flagVideo = noCaptureWindow[0]
    if flagVideo is True:
        noCaptureWindow[0] = False
        p(F'{standard_distance}[bright_green i b]Window Capture Started !')
    else:
        noCaptureWindow[0] = True
        p(F'{standard_distance}[bright_magenta i b]Window Capture Paused !')
        """Start automation"""


# just for the initial window capture
def remembering_movies():
    """ Only for video capture not for anything else"""
    """Writes to json file"""
    no_of_rec = 1000 # how many videos do you want to keep track
    func = str(current_function_name())
    """captures every 5 seconds"""
    THREAD_HASH[func] = [True, True, 5]
    # records of previous recorded video files
    video_dir = all_file_paths["Video Window Capture"] \
                if not nsfw[0] else all_file_paths["Explicit Videos"] # the database of videos

    """ capture the elapsed time of videos """
    def _timecode_logger(_filename:str) -> None:
        __threshold = 50 # the maximum number of timecodes per video
        try:
            """
            Extract the filename from the extension and suffix

            """
            _additional0 = "- PotPlayer"
            """
            There's one specific time where it only detects the name potplayer, which is not acceptable
            """
            if _additional0 in _filename: _filename = _filename[:-12]

            # project specific
            detect_image_and_capture_timecode()
            __screenshot_filename = f"{all_file_paths["Last seen screenshot"]}\\{_filename}.png"
            screenshot(__screenshot_filename) # just take the screenshot
            __timecode = get_potplayer_timecode() # the elapsed timecode
            r = readfile(all_file_paths["Video timecode logs"])
            __video_screenshot_names = readfile(all_file_paths["Last seen screenshot video names"])
            if _filename in r.keys():
                if len(r[_filename]) >= __threshold:
                    del r[_filename][0] # delete from front
                r[_filename].append(__timecode)
            else:
                r[_filename] = [__timecode]

            if _filename in __video_screenshot_names.keys():
                pass
            else:
                __video_screenshot_names[_filename] = __screenshot_filename

            write_json(all_file_paths["Last seen screenshot video names"], __video_screenshot_names)
            write_json(all_file_paths["Video timecode logs"], r)
            """ write the file """

        except Exception as _ex:
            pass


    temp = readfile(video_dir) # read the json file
    store = deque(maxlen=no_of_rec) # appends at the end and ges rid of the first ones

    for k,v in temp.items(): # write the read files from json file
        store.append(v)

    def read_and_write_file():
        #_log(video_log_dir, 'Stepping into loop for writing window title')
        while True:
            ##_log(video_log_dir, 'Sleeping for 5 seconds')
            time.sleep(THREAD_HASH[func][2]) # for 1 second sleep for each window capture
            if THREAD_HASH[func][0] == True:
                if noCaptureWindow[0] is False:
                    try:
                        window_title = pyautogui.getActiveWindowTitle() # get the title of the mp4 file
                        ''' flag = format_checker(window_title) '''
                        flag = window_title.endswith('PotPlayer')
                        """
                        You may change this for avoiding the only potplayer keyword
                        """
                        if flag:
                            try:
                                # find the index, if found then remove the previous and add to the latest index
                                idx = store.index(window_title)
                                del store[idx]
                                store.append(window_title) # append at last of the deque
                                #_log(video_log_dir, f'Found a duplicate and replaced with {window_title}')
                            except ValueError:
                                # if not found entirely then just add to the last of the deque
                                store.append(window_title)
                                #_log(video_log_dir, f'Added new item {window_title} to the list')

                            _timecode_logger(window_title)
                            """ log the timecode and take the screenshot """
                            writefile(video_dir, store)
                            #_log(video_log_dir, 'Writing to file')
                    except Exception as e:
                        """ 20-07-2024 """
                        p(f'{standard_distance}[bright_red i b]{e} occured ! Cannot capture window title')

            else:
                thread_terminator(func, func)
                break

    read_and_write_file()




"""Just appends makes the list of all videos in hdd and ssd"""
def video_thread(): # project specific

    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 60 * 5] # 180 seconds

    #_log(video_log_dir, 'Initialized Array and entering loop')
    __idx = 0 # it's for the initial loading time of the script
    _pp = PRINTER()

    while True:
        """
        Thread Alert !!!
        """
        if THREAD_HASH[func][0] is True:
            try:

                __temp_array = []
                if __idx == 0: __start_time = time.time()

                '''Append all the video files to the array, generated by the FILE_MANAGER class'''
                for _every_dir in all_file_paths["Possible Video Locations"]:
                    temp_array__ = FILE_MANAGER(_every_dir).only_video()
                    __temp_array.extend(temp_array__)

                # remove the previous array and append the updated list
                project_movie.clear()
                """The all video files array"""
                project_movie.extend(__temp_array)

                if __idx == 0: _pp.call(f"Time took {time.time() - __start_time} seconds",'specific')

                """ Make an inner loop for time of interval 1 second """
                for _secs in range(THREAD_HASH[func][2]):
                    if THREAD_HASH[func][0] is False:
                        p(f'{standard_distance}[bright_yellow i b]Elapsed '
                          f'{_secs} seconds out of {THREAD_HASH[func][2]}')
                        break
                    else:
                        """ sleep for 1 sec """
                        time.sleep(1)

            except Exception as e:
                p(e)
        else:
            thread_terminator(func, func)
            break
        __idx += 1



""" gets the path from the filename """
"""
Can be optimized using binary search to reduce search delay
"""
def reverse_engineer(filename):
    """a child funtion of remembering movies"""
    for i in project_movie:
        """ project movie is basically the all videos array """
        path = None
        string = filename

        """ Make filter in the flag keyword seperated by own management """
        try:
            _flag = i[1] <= 700
        except TypeError: # 21 - 07 - 2025
            # None Type Error handler
            # None means too small, lets say that is true xD
            _flag = False
        """
        Was bugging the whole time, so shut it off
        """
        """ the size of the video """
        """ i[1] small = incogni = True """


        if string in i[0]:
            #print(i)
            path = f'{i[4]}\\' #relative_path_from_file(i[0])
            """ Had forgotten the extra backslash that continued to be the bug of the program afterwards """
            return [path,_flag]



def drop_the_needle(): # gathers all the names of the videos
    """joins the filename with the file path"""
    #video_dir = LOCAL + "\\Vault\\videos.json" # the database of videos
    video_dir = all_file_paths["Video Window Capture"] if not nsfw[0] else all_file_paths["Explicit Videos"]
    a = readfile(video_dir)
    """ The main list for video names """
    _records = []
    """ The errors along the way """
    _error_list = []

    #x = prompt("[i b]Filter >>> ")
    x = True

    for k,v in a.items():


        idx = 0
        for i,j in enumerate(v):
            if j == '-':
                """
                get the name separating of the potplayer extension
                """
                idx = i
        final_name = v[:idx-1] # the filtered name
        """ The actual name other than the - Potplayer suffix """
        #r = reverse_engineer(final_name, incogni=False  if x == 'y' or x == 'Y' else True) #actual directory
        """ Removed the incogi """
        r = reverse_engineer(final_name)

        _native = False if x == 'y' or x == 'Y' else True
        """ The flag for appending to the final list """

        #print(r)
        try:
            """ The actual filtering happens in the method before """
            full_path = f"{r[0]}{final_name}"
            """ r[0] is the filename and r[1] is the flag """
            if r[1] == True and _native == True:
                _records.append(full_path)
            elif r[1] == True and _native == False:
                continue
            else:
                #print(full_path)
                _records.append(full_path)
        except Exception as e:
            """ Something else happened """
            _er = f'{standard_distance}[red i b]{e}'
            _error_list.append(_er)
            #_records.append(full_path)
    p(f'{standard_distance}[bright_yellow]Errors encountered [bright_red i b]{len(_error_list)}')
    """ _records are the final list to be displayed """
    return _records


def video_removal_from_json():
    """ Removes the videos from json file where videos are captured """
    os.system('cls')
    __bad_words = readfile(all_file_paths["Explicit Keywords"])
    __god_words = readfile(all_file_paths["Ignore Good Words"])
    nl()
    recenter_v2(' WARNING !!! ', '[bright_red on white i b blink]')
    recenter_v2('HIGHLY SENSITIVE DOCUMENT - PROCEED WITH CAUTION',
                '[bright_red i b]')
    nl()
    dick = OrderedDict(readfile(all_file_paths["Video Window Capture"]) if not nsfw[0] else \
        readfile(all_file_paths["Explicit Videos"]))
    """ Display the items to select from """
    for k,v in dick.items():
        p(f'{standard_distance}[i b][bright_blue]{k}\t[bright_green]{underliner(v,__bad_words)}')

    nl()
    _pro = prompt("Enter the index separated by space >-> ","bright_red i b blink2")
    """ break if the input is not correct """
    if _pro == '':
        return
    elif '-' in _pro:
        """ add all the index between that range """
        _index = []
        __temp = _pro.split('-')
        __range = []
        for __item in __temp:
            __range.append(int(__item.strip()))
        for __num in range(__range[0], __range[1]+1):
            _index.append(str(__num))

    else:
        """ Error handled by the decorator """
        _index = _pro.split(' ') # the actual index of all the culprits



    p(f'\n{standard_distance}[green1 i b]You have selected the following {len(_index)} items >->')
    for i in _index:
        p(f'{standard_distance}[bright_yellow i b]{underliner(dick[i],__bad_words)}')

    nl()
    _ex_names = []
    """ Potential new explicit keyowrds """
    _x = prompt('Continue ??? Y / y >>> ',"i b")
    if _x in ["y","Y"]:
        """ Have to stop the thread to stop from interfearing wih he json file """
        THREAD_HASH["remembering_movies"][0] = False


        """ Do something"""
        
        _new_dick = OrderedDict()
        idx = 0
        """ Delete the selected indicis """
        for i in _index:
            _ex_names.append(dick[i])
            """ Append to new potential explicit keywords for later use """
            name_ = dick[i]
            recycle_names(name_)
            
            del dick[i]
        """ Adjust the key values + / - """
        for k,v in dick.items():
            _new_dick[str(idx)] = v
            """ Adjust the index by 1 for the next one and it's a string """
            idx += 1
        """ new dick is the final adjusted dictionary """
        p(f'\n{standard_distance}[bright_white b i blink]The adjustment completed successfully !!!')
        """ The COMMAND """
        write_json(all_file_paths["Video Window Capture"], _new_dick)


        """ Ask user for filtering explicit keywords """
        _ex_path = __bad_words
        """ No set needed cauz the array is already unique """
        """ Merge the names and make lower() """
        _new_names = set()
        for _e in _ex_names:
            splitted = split_characters(_e)
            for _s in splitted:
                _new_names.add(_s)
        _filtered_names = []
        """ final list before appending names """
        pr = PRINTER([
            'Do you have the time to filter the keywords ??? >>> ',
            'Thanks anyways, Have a wonderful time !!!',
            "The new listed keywords are >>> ",
            "The new keywords written to file."
        ])
        _inp = prompt(pr.array[0],'bright_cyan i b')
        if _inp in ['Y','y']:
            for _n in _new_names:
                if _n not in __god_words:
                    _not = prompt(f'{_n} >>> ')
                    if _not in ['Y','y']:
                        """ append to the final list"""
                        _filtered_names.append(_n)
                        #pr(f'Appended {_n} to the list','info')
                    else:
                        """ Do nothing or is a good keywords"""
                        __god_words.append(_n)
            """ Show the listed keywords """
            pr.call(pr.array[2], 'info')
            _final0 = [i.lower() for i in _filtered_names if i.lower() not in _ex_path]
            """ The name that are not already in the list or new """
            pr.call(" ".join(_final0), 'info')
            _ex_path.extend(_final0)
            nl()
            """ Write to file """
            pr.call(pr.array[3], 'highlight')
            writefile(all_file_paths["Explicit Keywords"], _ex_path)
            writefile(all_file_paths["Ignore Good Words"], __god_words)

            nl()

        else:
            pr.call(pr.array[1],'info')



        _thr = assistant(remembering_movies)
        _thr.start()
        p(f'{standard_distance}[bright_cyan i b blink]Started the vindow capture thread automation')


    else:
        """ Do nothing """
        p(f'\n{standard_distance}[bright_white b i blink]Nothing done, the way it was !!!')


# project specific
def detect_image_and_capture_timecode() -> None:
    """ locates the button image of potplayer and captures the image of timecode right next to it """
    _buttons = all_file_paths["PotPlayer Buttons"]  # potplayer buttons path
    _path = all_file_paths["PotPlayer timecode"]  # timecode capture path
    _buttons_location = pyautogui.locateOnScreen(_buttons)
    _buttons_width = 163 # fixed
    _buttons_height = 41 # fixed
    # Box(left=1274, top=985, width=163, height=41)
    """ make adjustments as necessary """
    _startX = int(_buttons_location.left + _buttons_width)
    _startY = int(_buttons_location.top) + 5
    _endX = _buttons_width - 46
    _endY = _buttons_height - 5
    """ the exact image location """
    pyautogui.screenshot(_path, region=(_startX, _startY, _endX, _endY))

# project specific
def get_potplayer_timecode() -> list[int]:
    __path = all_file_paths["PotPlayer timecode"]
    __extracted_text = image_text_detect(__path)
    """ 00:49:03 / 02:17:21 """
    __temp = __extracted_text.split('/')
    __current_time = list(map(int, __temp[0].strip().split(":")))
    __video_length = list(map(int, __temp[1].strip().split(":")))

    __elapsed = (__current_time[0] * 3600) + (__current_time[1] * 60) + (__current_time[2])
    __target = (__video_length[0] * 3600) + (__video_length[1] * 60) + (__video_length[2])
    __remaining = __target - __elapsed

    return [__target, __elapsed, __remaining]


def next_video_guesser(inVideoTitle : str = None):

    """It generates the sxxexx sequence for matching string"""
    """
    only for the tv series
    """

    """ Have to stop the thread to stop from interfearing wih he json file """
    THREAD_HASH["remembering_movies"][0] = False

    if inVideoTitle == None:
        _sorted_movie_name = sorted([extract_filename(i[0]) for i in project_movie])  # temporary movie infusion
        # Sample format -> "J0hnny-Engl1sh-2003-720p-hdp0pc0rns.mp4 - PotPlayer"
        _file = readfile(all_file_paths['Video Window Capture'])
        """ The already captured video names """
        old_name = _file[str(sorted(int(i) for i in _file.keys())[-1])]
        """ The name before addition of extra additon """
    else:
        assert inVideoTitle.endswith('Potplayer')
        old_name = inVideoTitle

    _new_name = old_name[:-12]
    """ Remove the - PotPlayer suffix of the filename """

    # _new_name = "Friends.S02E50.The.One.After.the.Superbowl.Part1.720p.BluRay.2CH.x265.HEVC-PSA.mkv - PotPlayer"
    _nums = _seasons() + _seasons_v2()
    """ Get the generated array from the above method """
    error_catch = False # if there is . in the middle of the name
    _flag = False
    _found = []  # season episode, index, index of found

    """
    Finds the first type of permutation 
    """

    for idx, i in enumerate(_nums):
        if i.lower() in _new_name.lower():
            _flag = True
            """ Found the match """
            _found.append(i.lower())
            """ i is the syntax of the s--e-- """
            _found.append(idx)
            """ idx is the index of the genertaed syntax """
            
            nextEp__ = _new_name.lower().index(i.lower())

            _found.append(nextEp__)
            """ append the index of the already searched name """
            break


        elif f'{i[:3]}.{i[3:]}'.lower() in _new_name.lower():
            _flag = True
            """ Found the match """
            _found.append(f'{i[:3]}.{i[3:]}'.lower())
            """ i is the syntax of the s--e-- """
            _found.append(idx)
            """ idx is the index of the genertaed syntax """
            _found.append(_new_name.lower().index(f'{i[:3]}.{i[3:]}'.lower()))
            error_catch = True
            """ append the index of the already searched name """
            break

    if error_catch is True:
        """ the . is present in the video name, generate another set of seasons """
        _nums = _seasons_v2()
    """ if not found try to find in the second type of permutation """

    p(_found)
    if _flag is True:

        """ Make a counter for orderly iteration of nums """
        num_idx = 1
        _local_flag = False

        """ Two different loops is necessary for crosschecking the names"""
        while _local_flag is False:

            """
            
            Optimization Point =>
                can store the latest requested 

            """
            _nstring = _new_name[:_found[2]] + _nums[_found[1] + num_idx]
            """ Append the index + 1 value of the syntax """

            for idx, s in enumerate(_sorted_movie_name):
                """
                Fixed on 18-06-2025 01:22 AM ! Yeah that later !!!, it was the .lower() function
                """
                if _nstring.lower() in s.lower():
                    """
                    _nstring is already lower
                    """
                    _final = s + " - PotPlayer" # Add potplayer suffix to the latest video
                    p(f'{standard_distance}[green1 b i]The new string is '
                      f'{underliner(_final, [_nums[_found[1] + num_idx]])}')

                    #p(f'{standard_distance}[bright_cyan i b]New constructed string is {_nstring} from '
                    p(f'{standard_distance}[green1 i b]Previous '
                      f'[bright_yellow i b]{underliner(old_name, [_found[0]])}')

                    _inp = prompt('Continue ? Y / y >>> ')
                    if _inp in ['Y','y']:
                        """Write to the file"""
                        """Sort the keys to ascending order and add the max ones"""
                        _video_file = readfile(all_file_paths["Video Window Capture"])
                        _key = str(max([int(i) for i in _video_file.keys()]) + 1) # Added + 1
                        _video_file[_key] = _final

                        """ Write to the file """
                        write_json(all_file_paths["Video Window Capture"], _video_file)

                        """ Show the confirmation """
                        p(f'{standard_distance}[i]Written {_key} : {_final}')



                    else:
                        p(f'{standard_distance}[bright_yellow i b]Have not done anything')
                    _local_flag = True
                    break

                else:
                    #p(f'[bright_red i b]Not Found')
                    pass
            num_idx += 1

    else:
        """If the target is a movie or does not have any sequel to it then it will show something like this"""
        p(f'{standard_distance}[white i b]Currently searching for [bright_cyan]{_new_name}')
        p(f'[bright_red i b]{standard_distance}Probably not in the list / Movie Type [bright_yellow i b]'
          f'Please use for TV Series Genre')

    """ Start the thread after the flag is False """
    _thr = assistant(remembering_movies)
    _thr.start()
    p(f'{standard_distance}[bright_cyan i b blink]Started the vindow capture thread automation')




""" Method specific, for swiching to next episodes in middle of another one """
def video_assistant(_active_video_name: str):
    #p(f'{standard_distance}Upgraded to next_video_guesser() fucntion ...')
    #next_video_guesser(_active_video_name)
    #return

    """ get the active video name from outside """
    #_sorted_movie_name = sorted([i for i in project_movie])  # temporary movie infusion

    """ The already captured video names """
    old_name = _active_video_name
    """ The name before addition of extra addition """
    _new_name = old_name[:-12]
    """ Remove the - PotPlayer suffix of the filename """

    error_catch = False # if there is . in the middle of the name

    # _new_name = "Friends.S02E50.The.One.After.the.Superbowl.Part1.720p.BluRay.2CH.x265.HEVC-PSA.mkv - PotPlayer"
    _nums = _seasons() + _seasons_v2()
    # removed the depracated method of calling he previous funcion that had only one ype of seasons list
    """ Get the generated array from the above method """
    _flag = False
    _found = []  # season episode, index, index of found


    for idx, i in enumerate(_nums):
        if i.lower() in _new_name.lower():
            _flag = True
            """ Found the match """
            _found.append(i.lower())
            """ i is the syntax of the s--e-- """
            _found.append(idx)
            """ idx is the index of the genertaed syntax """
            
            nextEp__ = _new_name.lower().index(i.lower())

            _found.append(nextEp__)
            """ append the index of the already searched name """
            break


        elif f'{i[:3]}.{i[3:]}'.lower() in _new_name.lower():
            _flag = True
            """ Found the match """
            _found.append(f'{i[:3]}.{i[3:]}'.lower())
            """ i is the syntax of the s--e-- """
            _found.append(idx)
            """ idx is the index of the genertaed syntax """
            _found.append(_new_name.lower().index(f'{i[:3]}.{i[3:]}'.lower()))
            error_catch = True
            """ append the index of the already searched name """
            break

    """ flag is that the word is found in the whatever that is out there """
    if error_catch is True:
        """ the . is present in the video name, generate another set of seasons """
        _nums = _seasons_v2()


    if _flag is True:

        """ Make a counter for orderly iteration of nums """
        num_idx = 1
        _local_flag = False

        """ Two different loops is necessary for crosschecking the names"""
        while _local_flag is False:

            _nstring = _new_name[:_found[2]] + _nums[_found[1] + num_idx]
            """ Append the index + 1 value of the syntax """

            for idx, s in enumerate(project_movie):

                if _nstring.lower() in s[3].lower():
                    """ Do not append the potplayer suffix """
                    #_final = s + " - PotPlayer"  # Add potplayer suffix to the latest video
                    _final = s[3]
                    p(f'{standard_distance}[green1 b i]The new string is '
                      f'{underliner(_final, [_nums[_found[1] + num_idx]])}')

                    # p(f'{standard_distance}[bright_cyan i b]New constructed string is {_nstring} from '
                    p(f'{standard_distance}[green1 i b]Previous '
                      f'[bright_yellow i b]{underliner(old_name, [_found[0]])}')


                    """
                    Kill the potplayer process
                    """
                    pp = PRINTER()
                    try:
                        processName__ = 'PotPlayerMini64.exe' # potplayer process name
                        os.system(f'taskkill /f /im "{processName__}"')
                        pp.call('Killed PotPlayer window and process !!!')
                        time.sleep(1)
                    except Exception as exp__:
                        pp.call(f'{exp__} happened !!!')


                    """ 3 is the file name , 0 is directory """
                    os.startfile(s[0])


                    _local_flag = True
                    break

                else:
                    # p(f'[bright_red i b]Not Found')
                    pass
            num_idx += 1


    else:
        """If the target is a movie or does not have any sequel to it then it will show something like this"""
        p(f'{standard_distance}[white i b]Currently searching for [bright_cyan]{_new_name}')
        p(f'[bright_red i b]{standard_distance}Probably not in the list / Movie Type [bright_yellow i b]'
          f'Please use for TV Series Genre')





def video_gesture_detector():
    """ takes keylogs from keylogs method """
    func = current_function_name()
    THREAD_HASH[func] = [True, True, 5, deque([], maxlen=10), 0]
    pp = PRINTER()
    while True:
        time.sleep(THREAD_HASH[func][2])
        if THREAD_HASH[func][0] is True:
            """ detect for the last five of the keystrokes """
            try:
                __array = [i[0] for i in THREAD_HASH["capture_keylogs"][3]]
                if "right ctrl right ctrl right ctrl right ctrl right ctrl" in ' '.join(__array):
                    pp.call('Captured Gesture -> Working on it ...', 'info')
                    for __ in range(9):
                        THREAD_HASH["capture_keylogs"][3].append(['',datetime.now()])
                    pp.call("Added garbage value to avoid crash",'info')
                    __window_title = get_window_title()
                    if 'PotPlayer' in __window_title:
                        video_assistant(__window_title)
                        #next_video_guesser(__window_title)
                    else:
                        pp.call("No video found", 'error')
                        pp.call("PotPlayer not in window title. Please follow the protocols", 'info')

            except:
                pass


        else:
            thread_terminator(func, func)
            break


""" PROJECT SPECIFIC ONLY FOR CAPTURING MOVIES AND TV SERIES OR VIDEOS """
class MOVIE_ROW_DECORATOR:

    def __init__(self, store):
        self.store = store # the main array

        self.wrap = True
        self.cleanup = True # clean the file directory
        self.choice = None # choice is the user input
        self.thumbnail_view = False
        self.thumbnail_per_line = 3
        self.backup_list = []
        self.lastIndex = [-1] # will be 0 after first addition and so on


    
    def get_watchtime(self, _list:list) -> str:
        """ should be a lst of lists """
        #_list.sort(key = lambda x: x[1]) # sort by elapsed
        __latest = _list[-1] # the last watching activity
        __total = __latest[0]
        __elapsed = __latest[1]
        __remaining = __latest[2]

        try:
            __percentage = __elapsed * 100 / __total
            __percentage = min(__percentage, 100)
        except ZeroDivisionError : __percentage = 0

        __string = ""
        if __percentage < 33: __string += red_circle
        elif __percentage < 66: __string += blue_circle
        elif __percentage < 90: __string += yellow_circle
        else: __string += green_circle

        #__string += f' [i]{__percentage:.2f}%[/i]'
        __string += f' [i]{str(math.floor(__percentage)).zfill(3)}%[/i]'
        """return integer percentage instead of float, cause no one cares !!!"""

        return __string

    """ Its always the same """
    @lru_cache
    def display(self):

        MAX_NAME_LENGTH = 70
        #from itertools import zip_longest

        """
        Displays the movies and tv series by name, index, percentage
        """
        _sea = _seasons() + _seasons_v2()
        """load both season types"""
        nl(2)
        if len(self.store)==0:
            """assuming it will never be zero"""
            nl()
            """ The list is empty """
            console.print(Align(Panel("[bright_red i b]The list is empty"),align = 'center'))
            nl()
        else:
            _timecodes = readfile(all_file_paths["Video timecode logs"]) # the timecode of al videos

            """ Create group coloring for the names of videos """
            dick = group_creator([extract_filename(i) for i in self.store])
            """ returns a color for each name """




            groupTvDisplay = set()
            displayArray = []

            for idx,res in enumerate(self.store):
                """ Extract the filenames from path directory """
                res = extract_filename(res)

                __watch_time = self.get_watchtime(_timecodes[res]) if res in _timecodes.keys() \
                    else f'{red_circle} 000%'

                laterDisplayName = res
                r = shortener(res, 120)
                _color = str(dick[res])

                """ Remove the extra suffix and garbages """
                r = video_name_formatter(r)

                isTV = False
                """ Make the string underlined if is a tv series """
                    
                

                """
                does not have to search thorugh episodes rather search the regex
                """
                # first check if the episodes are present or not
                _pattern = r"S\d{2}[\.]?E\d{2}" # using regex
                matches = [m for m in re.finditer(_pattern, r.upper())]


                if len(matches)!=0:
                    # isTv remins false
                    isTV = True
                    target__ = matches[0] # use only one target
                    __startIdx = target__.start() # starting index
                    __endIdx = target__.end() # last index

                    ep = [r[__startIdx:__endIdx+1]]
                    r = underliner(r,ep, big_style = '[b]', small_style = '[u]')

                    sideName = laterDisplayName[:__startIdx]
                    """clean the fullstop and the space"""
                    sideName = sideName.removesuffix('.')
                    sideName = sideName.removesuffix(' ')

                    """add some styles to it before adding"""
                    groupTvDisplay.add(
                        f'{sideName}'
                        )

                    """
                    
                for episode in _sea:
                    if episode.lower() in r.lower():
                        # If the string in the video name or is TV series 
                        ep = [episode]
                        r = underliner(r,ep, big_style = '[b]', small_style = '[u]')
                        isTV = True
                        break
                    elif f'{episode[:3]}.{episode[3:]}'.lower() in r.lower():
                        ep = [f'{episode[:3]}.{episode[3:]}']
                        r = underliner(r,ep, big_style = '[b]', small_style = '[u]')
                        isTV = True
                        break
                    """

                __shortName = r if len(r) < MAX_NAME_LENGTH else r[:MAX_NAME_LENGTH]

                """ No print only make changes to the string """

                rFinal = f'{__watch_time} [i]{__shortName}[/i]' # add watch time
                if not isTV:
                    rFinal += '[reverse] MOVIE [/reverse]'

                try:
                    '''Main coloring happens here'''
                    """
                    
                    console.print(f"{standard_distance}[{_color} b]"
                                  f"[i]{str(idx).zfill(3)}[/i]"
                                  f" {r}")
                    """
                    """Adding to another array which is not efficient which is not ideal"""
                    displayArray.append(
                                    f"{standard_distance}[{_color} b]"
                                    f"[i]{str(idx).zfill(3)}[/i] " # space after the index
                                    f"{rFinal}"
                                    )
                    """backup list is for the latest prompt and execution"""
                    self.backup_list.append(f"{standard_distance}[{_color} b]"
                                  f"[i]{str(idx).zfill(3)}[/i]"
                                  f" {rFinal}")
                    """MAin printing goes here"""
                    
                    self.lastIndex[0] += 1
                except Exception as e:
                    p(f'[bright_magenta i b]Exception {e}')



            
            
            """
            array0 = len(displayArray)
            delta__ = abs(array0 - len(groupTvDisplay))
            garbageArray__ = [" "] * delta__
            garbageArray__.extend(groupTvDisplay)

            """
            
            for d__ in displayArray:
                console.print(d__)
            

            try:
                groupTvDisplay.remove("")
            except:
                pass
            finally:
                __g = []
                for ij in groupTvDisplay:
                    __g.append(f'[{only_bright_colors()} i b]{ij}[/]')

                console.print(
                    Align(
                        Panel(' [bright_red b blink]| [/]'.join(__g), title = '[i][bright_cyan b]CURRENT WATCHLIST[/i]'),
                        align='center'
                    ))
                """
                Q__ = QUICK_TABLE([list(groupTvDisplay)], "")
                console.print(Q__.make_table())

                table__.add_column("\n".join(displayArray), style="cyan")
                table__.add_column("\n".join(garbageArray__), style="magenta")
                """

            #console.print(table__)

            nl(2)


    def random__(self):
        """Stop the window xapture"""
        noCaptureWindow[0] = True
        gather0__ = defaultdict(int)
        while True:

            start0 = time.time()
            x__ = readfile(all_file_paths["Random Video"])
            """read all the files"""
            folderPaths = x__['Repeat']
            joinArray0 = []
            for f__ in folderPaths:
                files0 = FILE_MANAGER(f__).file_info # all the details
                joinArray0.extend(files0)


            length0 = len(joinArray0)
            rand__ = random.randint(0,length0 - 1)
            found0 = joinArray0[rand__]
            gather0__[found0[3]] += 1

            Q__ = QUICK_TABLE([[str(v),k] for k,v in gather0__.items()], "")
            console.print(Q__.make_table())

            nl()
            p(f'{standard_distance}[bright_green i b]{found0[3]}')
            nl()

            p(f'{standard_distance}[bright_cyan i b]Delta => {time.time() - start0}')

            p__ = prompt('(y) to continue / (q) to exit ==> ',"i b")
            if 'y' in p__.lower():
                """
                start the file
                """
                os.startfile(found0[0])
            elif p__.lower() == 'q':
                break
            hold_on()

        noCaptureWindow[0] = False



    def prompt(self):
        x = prompt("Name / Index / ( random ) ==> ","bright_green i b")
        if x ==  "" or x == " ":
            pass

        elif x == '...':
            self.choice = self.lastIndex[0]

        elif x.isnumeric():
            """ just open the file or add some other options to it """
            self.choice = x

        else:
            """
            This part works with the strings
            """
            """ search the name and return its index """
            if 'random' in x.lower():
                self.random__()


            elif ' add' in x:
                """
                ############# DEPRECATED #####################
                """
                """Explicit videos, """
                _pp = PRINTER()
                __explicit_videos = readfile(all_file_paths["Explicit Videos"])
                __video_name_with_dir = self.store[int(x.split(" ")[1])]
                __only_name = extract_filename(__video_name_with_dir) + " - PotPlayer"
                __new_num = max([int(i) for i,j in __explicit_videos.items()]) + 1
                if __only_name not in __explicit_videos.values():
                    __explicit_videos[str(__new_num)] = __only_name
                    write_json(all_file_paths["Explicit Videos"], __explicit_videos) # write the file
                    _pp.call("Written file successfully", "info")
                else:
                    _pp.call("Already in the file. Skipping ...", "error")

            else:
                # a string of the tv show -> i.e. office
                lastValueStore = [None]
                for _every_video in self.backup_list:
                    if x.lower() in _every_video.lower():
                        """ mathced string """
                        p(f'{_every_video}')
                        lastValueStore[0] = _every_video
                """ Again get input """
                nl()
                __another_input = prompt("Add the index to play ==> ","b i")
                if __another_input.isnumeric():
                    """ Then run the fuction """
                    self.choice = __another_input
                    """lists the adress to run as video file for future"""
                elif __another_input == '...':
                    """add the last index, have to extract i guess"""
                    three_digit_numbers = re.findall(r'\b\d{3}\b', lastValueStore[0])

                    #__extractedLastName = lastValueStore[0].split(' ')
                    self.choice = int(three_digit_numbers[0])



    


    """
    plays the video file and opens the folder
    """
    def execute_file(self):
        __screenshots = readfile(all_file_paths["Last seen screenshot video names"])
        _filename = f'{self.store[int(self.choice)]}'
        __for_screenshot = extract_filename(_filename) # filename contains the full path so the name has to be extracted
        if __for_screenshot in __screenshots.keys():
            try:
                display_image_on_terminal(__screenshots[__for_screenshot])
            except Exception as __ex:
                p(f"{__ex} Occured")
            #p(__for_screenshot)
            get_key()
        os.startfile(_filename) # execute

    def execute_path(self):
        os.startfile(f"{relative_path_from_file(self.store[int(self.choice)])}")


# holds the full code together
"""
gathers the classes of different functions and executes them
"""
def rem_start(): # project specific
    aa = drop_the_needle()
    _r = MOVIE_ROW_DECORATOR(aa)
    _r.display()
    #_tab = RICH_TABLE_CREATOR([extract_filename(i) for i in aa], len(aa)).assign_values()
    #p(_tab)
    _r.prompt()
    try:
        _r.execute_file()
        _r.execute_path()
    except Exception as e:
        # project_printer(f'{LRED}{e}')
        p(f"{standard_distance}[bright_red i b u blink r]{e}")


        
"""
func = str(current_function_name())
THREAD_HASH[func] = [True, True]
"""

""" All in THREAD_HASH """
_threads = [

    remembering_movies, # Captures the window title every 5 seconds
    #browsing_history, # Appends the browsing history to a text file
    #movie_trailer, # Done
    #backup_creator, # Done
    backup__,
    video_thread, # Done
    idm_problem, # Done
    brightness_controller, # Done
    game, # Done
    #intro_skipper
    capture_keylogs, # Done
    #data_compiler, # Done
    #screensaver, # Done
    video_gesture_detector, # Done
]


""" 10 threads i action as of 2024 - 07- 24 """

_shortcut_ = lambda _x : readfile(f'{LOCAL}\\Vault\\settings.json')[_x]
# All the rich components should be in your code

def splash_screen() -> None:
    # gets the splash screen images and show a random one
    splash_files__ = all_file_paths['SplashScreenFolder']
    all_splash_files__ = os.listdir(splash_files__)
    chosen_one__ = random.choice(all_splash_files__)
    show_splash_with_fade(all_file_paths['SplashScreenFolder'] + '\\' +chosen_one__)


@deprecated(version='1.2.1', reason="You should use another function")
def main() -> None:

    splash_screen()
    tempRead = readfile(f'{LOCAL}\\Vault\\settings.json') # the whole file
    if tempRead['cleanup'] is True:
        p(f'{standard_distance}Scheduled cleaning for startup ...')
        cleanupLogs(False)

    """Start the threads"""
    _testing_mode = tempRead["maintenance_mode"]
    T = THREAD_CONTROLLER(_threads) # put all the threads in this function
    T.starter() if not _testing_mode else False

    #_P = PROCESS_CONTROLLER(_processes)  # put all the threads in this function
    #_P.starter() if not _testing_mode else False


    _menu_array = [[i[0] for i in store], math.ceil(len(store)/2)]


    while True:
        settings("counter")
        '''increment the value by 1'''
        _caption = (
                    f'{_battery_()}\n'
                    #f'\n[bright_yellow b]| yt / i / f / ll - video - important - py|[/]\n'
                    f'[bright_white o u b i]{readfile(f'{LOCAL}\\Vault\\settings.json')['counter']}[/]'
                    )
        #_elapsed = next(_it)
        #_todo_array = [todo_display(table_format=True), len(todo_display(table_format=True))]
        os.system('cls')
        logo_display()
        #menu_display()
        #todo_display()
        #streak_viewer("2024-08-10 17:00:00.451854")
        r = RICH_TABLE_CREATOR(
            _menu_array[0], _shortcut_("row_nums"),#max(_menu_array[1],(len(store)//2)+1), # +1 needed don't know why, it's a bug suppose
            #box_picker = box.ROUNDED,
            box_picker = box.SIMPLE,
            string_style = f'i b {only_bright_colors()}',
            num_style = f'i b {only_bright_colors()}',
            caption=_caption,
            num_side='left'
        )
        _tab1 = r.assign_values()
        '''
        _r = RICH_TABLE_CREATOR(_todo_array[0],_todo_array[1],
                                #group_coloring = True,
                                box_picker = box.ROUNDED,
                                #box_picker=box.SIMPLE_HEAVY,
                                string_style=f'i b {only_bright_colors()}',
                                num_style=f'i b {only_bright_colors()}'
                            ).assign_values()
        
        k = RICH_TABLE_CREATOR([],
                               box_picker = box.ROUNDED,
                               caption=_caption,
                               border_style='bright_cyan blink'
                               )
        z = k.combiner([r])
        k._display(z)
        '''
        r._display(_tab1)

        #p(Align(r, align='center'))

        #command_helper()

        """display the window capture is on or not"""
        wc__ = '[bright_green i b]Window Capture[/]'
        console.print(Align(f'{wc__}' + f'[blink]{green_circle}', align='center')) \
                            if noCaptureWindow[0] is False \
                            else console.print(Align(f'{wc__}' + f'[blink]{red_circle}', align='center'))



        """ Read the counter of accessing the video thread and get counter value """
        __counter = _shortcut_('counter')
        if __counter % 10 == 0:
            # get the prompt
            __pp = PRINTER()
            __pp.call("Do you wish to back up the files ??? - Press right arraow to continue >>> ",'info')
            __prompt = read_keyboard()
            __pp.call(__prompt)
            if __prompt == "right" :
                backup_creator()
                __pp.call("Backup DONE",'info')
                # install package manager
                __current_dir = os.getcwd()
                #subprocess.run([r'Package Manager\start.bat'])
                os.chdir(r'./Package Manager') # Again change the directory
                os.startfile('pkg_manager.py')
                __pp.call("Running Package Manager for Backup",'info')
                os.chdir('..') # again change the directory
            else:
                __pp.call("Backup skipped for now",'info')

            
        input_getter()


if __name__ == '__main__':


    #i1 = Test(20)
    #print(i1)
    main()


#_a = Advanced_Drive_Filter()
    #_a._search()







