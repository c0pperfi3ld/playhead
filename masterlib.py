

# C:\Users\miraj\AppData\Local\Programs\Python\Python313
import re

from printer_ import *  # custom printing library
from read_write import *  # read and write modules
from thread_process import *  # threads and process library

from libs_vars import *  # evry module apart from specific custom library type

# Pre-compiled regular expressions for TV Series indexing
_TV_INDEX_PATTERNS = [
    # Tier 1 (Standard): S01E01, S1E5, S01E105, S01.E05, S01_E05, S01E24-Name of the Episode.
    re.compile(r"s(\d{1,2})[._\s-]*e(\d{1,4})", re.IGNORECASE),
    
    # Tier 2: 1x05, 01x05, 02x105, 2 x 05
    re.compile(r"(?:^|[\s._\-\[\(])(\d{1,2})[._\s-]*x[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
    
    # Tier 3 (Explicit Words): Season 1 Episode 5 / Season 01 Ep 05 / Series 1 Ep 05
    re.compile(r"(?:season|series)[._\s-]*(\d{1,2})[._\s-]*(?:ep|episode)[._\s-]*(\d{1,4})", re.IGNORECASE),
    
    # Tier 4 (Abbreviated Without E): S1 - 11, S01 05, Season 1 - 05
    # Needs a separator between the season number and episode number.
    re.compile(r"(?:^|[\s._\-\[\(])(?:s|season)[._\s-]*(\d{1,2})[._\s-]+(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
    
    # Tier 5 (Episode Only): Episode 05 / EP 05 / Ep.05 / E112
    re.compile(r"(?:^|[\s._\-\[\(])(?:ep|episode|e)[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
    
    # Tier 6 (Parts): Part 1, Pt. 2 (Treat as Season 1, Episode X)
    re.compile(r"(?:^|[\s._\-\[\(])(?:part|pt)[._\s-]*(\d{1,4})(?:[\s._\-\]\)]|$)", re.IGNORECASE),
]

@lru_cache(maxsize=1024)
def tv_series_index(video_name: str) -> list:
    """Multi-tier TV series index parser.
    Returns: [span, pattern, season, episode, optional_override_title]
    """
    if not video_name:
        return [None, None, None, None]

    clean_name = os.path.basename(video_name) if ('/' in video_name or '\\' in video_name) else video_name

    for pat in _TV_INDEX_PATTERNS:
        ans = pat.search(clean_name)
        if ans:
            groups = ans.groups()
            span = ans.span()
            pattern_str = ans.group()
            if len(groups) == 2:
                season = str(int(groups[0])).zfill(2)
                episode = str(int(groups[1])).zfill(2)
            elif len(groups) == 1:
                season = "01"
                episode = str(int(groups[0])).zfill(2)
            else:
                continue
            return [span, pattern_str, season, episode]

    # Tier 5: Folder structure fallback (e.g. Downloads/Show Name/Season 1/05.mp4)
    if '/' in video_name or '\\' in video_name:
        parts = os.path.normpath(video_name).split(os.sep)
        if len(parts) >= 3:
            parent_folder = parts[-2]
            grandparent_folder = parts[-3]
            season_match = re.search(r"(?:season|s)[._\s-]*(\d{1,2})", parent_folder, re.IGNORECASE)
            if season_match:
                season = str(int(season_match.group(1))).zfill(2)
                ep_match = re.search(r"(?:^|[\s._\-\[\(])(\d{1,3})(?:[\s._\-\]\)]|$)", clean_name)
                if ep_match:
                    episode = str(int(ep_match.group(1))).zfill(2)
                    return [(0, len(clean_name)), clean_name, season, episode, grandparent_folder]

    return [None, None, None, None]

get_hostname = lambda : os.popen('hostname').read() # return the hostname of the PC

class PARENT_PATH:
    def __init__(self):
        self.current = os.path.dirname(os.path.realpath(__file__))
        self.parent = os.path.dirname(self.current)
        sys.path.append(self.parent)



# shortens a string according to the user given length
"""Returns the string in xxxxx.....xxxxx format"""
shortener = lambda url, length = 70:  url if len(url) <= length else url[:length//2] + '...' + url[-(length//2):]
relative_path = lambda query = str : os.path.join(os.path.expanduser('~'), f'{query}')

''' returns time difference of two datetime returns '''
time_difference = lambda first_time, later_time : (later_time - first_time).total_seconds()
""" Strips the addional milliseconds then returns the datetime method """
string_to_datetime = lambda _string : datetime.strptime(_string.split('.')[0], "%Y-%m-%d %H:%M:%S")



def display_image_on_terminal_backup():
    # uses the climage module
    # Convert the image into 50px * 50px, as the convert_array function does not
    # perform resizing.
    img = Image.open(__image_path).convert('RGB').resize((50, 50))
    arr = img
    output = climage.convert_array(arr, is_unicode=True)
    return output


def display_image_on_terminal(__image_path:str) -> None:
    # https://term-image.readthedocs.io/en/stable/api/image.html#term_image.image.BaseImage.draw
    image = from_file(__image_path)
    # h_align = left / center / right
    # v_align = top / middle / bottom
    image.draw(h_align='center', v_align='middle', pad_width=0, pad_height=0, scroll=True, animate=False)


def adjust_dictionary(dick:dict) -> dict: 
    """ just sorts the keys by index """
    __idx = 0
    __new_dick = OrderedDict()
    for __key, __val in dick.items():
        __new_dick[str(__idx) if type(__key) == str else __idx] = __val
        __idx += 1
    return __new_dick


""" Error Handler for traceback """
""" Just passes the functions if errors occured and displays the traced message """
def error_handler(fun):
    def wrapper(*args, **kwargs):
        try:
            x = fun(**args, **kwargs)
            return x
        except Exception as _ex:
            console.print(Panel(Align(f"[bright_red i b]{_ex}[bright_yellow] occured",align='center'),
                                title='[bright_cyan i b o u blink]BOOGEYMAN TRACEBACK'))
    return wrapper
    
def restart():
    os.execv(
        sys.executable,
        (sys.executable, *sys.argv),
    )

'''Creates backup of file by comparing their size in hdd'''
def backup(filename:str) -> None:
    # The filename cintains full path to file
    ''' b_filename = f'{filename[:-4]}_backup{filename[-4:]}' # backup filename '''
    b_filename0 = filename.rsplit('.') # just gets the filename to an array
    b_filename = b_filename0[0] + '_backup.' + b_filename0[1] # the backup names are the array of words
    """Formats the filenames"""
    _flag = os.path.exists(b_filename) # check of the backup file exists or not
    if _flag:
        """ If the file exists """
        file_size = get_file_size(filename,'bytes')
        b_file_size = get_file_size(b_filename,'bytes')

        path = relative_path_from_file_v2(filename)
        source = filename
        destination = b_filename
        #print(destination)

        if file_size > b_file_size:
            # if file size is greater then replace the copy the file to directory
            try:
                shutil.copyfile(source, destination)
            except Exception as e:
                p(f'{standard_distance}[bright_red i b blink]{e} occured !')
    else:
        '''The path does not exist, just copy the file and create a new one'''
        path = relative_path_from_file_v2(filename)
        source = filename
        destination = b_filename

        shutil.copyfile(source, destination) # copy the files
        p('[bright_green i b]File created for the first time successfully !!!')


""" makes a backup in the folder named backup """
def backup_v2(filename_:str, foldername_ = "Backup") -> list[bool, any]:
    parent_dir_name_ = relative_path_from_file_v2(filename_) # get the parent dir name
    only_filename_ = extract_filename(filename_) # extract the filename
    backup_folder_name_ = parent_dir_name_ + '\\' + foldername_# the backup folder name
    backup_filename_ = backup_folder_name_ + "\\" + only_filename_ # the destinated filename
    
    flag_ = os.path.exists(backup_folder_name_) # check if the file exists or not 
      
    if not flag_:
        # make the folder
        os.system(f"mkdir {backup_folder_name_}")
    try:
        shutil.copy(filename_, backup_filename_)
        return [True, 0]
    except Exception as __ex:
        return [False, __ex]



""" Another way func.__name__ -> where the function is already passed as parameter """
current_class_name = lambda name : name.__name__
current_function_name = lambda: inspect.stack()[1][3]
current_function_args = lambda fun : inspect.signature(fun)
current_file_name = lambda : os.path.basename(__file__)



# add to the dictionary of Trash filenames
def recycle_names(_filename:str) -> None:
    __file = readfile(all_file_paths["Trash"])
    __file[str(datetime.now())] = [_filename]
    write_json(all_file_paths["Trash"], __file)



# Pydirectinput clicks and image if has a screenshot, finds the location and clicks on it
def clicker(ima, tm = 1, accuracy = .7) -> None: # clicks on an image and uses confidence level and sleep time
    time.sleep(tm)
    x,y = pyautogui.locateCenterOnScreen(f"{ima}", confidence = accuracy)
    pydirectinput.moveTo(x,y)
    pydirectinput.click()


def skip(func): # decorator to skip a function without execution
    def wrapper(): pass
    return wrapper

# calculates the percent on a total of given parameters
percent_calcualtor = lambda total, subtotal, within = 100: float(subtotal) * within / float(total)

# checks the available disk space of harddrive -> given a disk Drive Letter / String
def check_disk_usage(directory:str):

    KB = 1024
    MB = 1024 * KB
    GB = 1024 * MB

    t_ = shutil.disk_usage(directory).total / GB
    u_ = shutil.disk_usage(directory).used / GB
    f_ = shutil.disk_usage(directory).free / GB

    return f'{t_:.3f}',f'{u_:.3f}',f'{f_:.3f}'

""" Under development but not finished yet """
class SCREEN_SAVER:
    def __init__(self, delay = 1):
        self.delay = delay
        self.store = deque([time.time()],maxlen=4)
        #self.diffs = deque([],maxlen=5)
    def _key_retriever(self):
        # gets the keystrokes
        while True:
            _k = get_key()
            self.store.append([_k, time.time()])
    def start(self):
        _thread1 = assistant(self._key_retriever)
        #_second = assistant(self._get_time)
        _thread1.start()
        #_second.start()
        while True:
            time.sleep(self.delay)
            try:
                #_diff = f'{time.time() - self.store[-1][1]}'
                yield f'{time.time() - self.store[-1][1]}'
                #self.diffs.append(_diff)
            except TypeError:
                #project_printer(f'{e} Error Occured')
                continue

# formats today's date and puts into string format, just the date not anything else xx-xx-xx
today_formattted = lambda : str(datetime.today()).split(" ")[0]

# A flag to NSFW - True or False
nsfw[0] = readfile(all_file_paths["Settings"])["nsfw"]

# makes blind for explicit videos, puts random characters to the names
def explicit_video_sperator(all_files:list, sty = random.choice(['*','-','/'])) -> list:
    explicit_keywords = readfile(all_file_paths['Explicit Keywords'])
    filtered_list = []
    for i in all_files:
        _flag = False
        for j in explicit_keywords:
            if not _flag and j in i.lower():
                _flag = True
                _temp = sty * len(i)
                filtered_list.append(_temp)
                break
        if not _flag:
            filtered_list.append(i)
    return filtered_list



def rotated( array_2d:list) -> list: # rotates an image by 90 degrees
    list_of_tuples = zip(*array_2d[::-1])
    return [list(elem) for elem in list_of_tuples]

# gets the directory size
def get_dir_size(start_path, format_ = 'gb') -> float:
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(start_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            # skip if it is symbolic link
            if not os.path.islink(fp):
                total_size += os.path.getsize(fp)

    if format_ == 'gb' : total_size = total_size / 1024**3
    elif format_ == 'mb' : total_size = total_size / 1024**2

    return total_size


@lru_cache
def get_file_size(file_path, unit='mb'): # get file size of the given path
    try:
        file_size = os.path.getsize(file_path)
        exponents_map = {'bytes': 0, 'kb': 1, 'mb': 2, 'gb': 3}
        if unit not in exponents_map:
            raise ValueError("Must select from \
            ['bytes', 'kb', 'mb', 'gb']")
        else:
            size = file_size / 1024 ** exponents_map[unit]
            return round(size, 3)
    except:
        pass

""" Currently not used anywhere """
# A multi-threading app for fileIO in realtime
class MULTI:
    # 21 - 08 - 2023
    def __init__(self, filename, timeout = 1):
        self.timeout = timeout # default is set to 1
        self.filename = filename # the file to read
        self.store = [] # the files contents are stored in this one
        self.flag = False

    def start(self):
        engine(self.runner) # the original threading app

    def runner(self):
        while not self.flag:
            time.sleep(self.timeout)
            self.assign()

    def fileIO(self):
        self.store.clear()
        l = readfile(filename)
        self.store.extend(l)

    def assign(self): # selects what to do
        self.filename()


class GRAPH:
    # displays the graph given by a dictionary and shows horinzontally
    # Changelog
    # 22 - 08 - 2023
    def __init__(self, dick:dict, total:int, limit:int):
        self.visual = '██'
        self.extreme = '=='
        self.limit = limit
        self.total = total
        self.all_keys = sorted([i for i in dick])
        self.dictionary = {i:dick[i] for i in self.all_keys}
        self.divide_by_3 = self.total // 3

    def color_selector(self,percent:int) -> str: # not used commonly -> Deprecated
        color = None
        if percent >= self.divide_by_3 * 2: color = LRED
        elif self.divide_by_3 <= percent < self.divide_by_3*2: color = LYELLOW
        else: color = LGREEN
        return color

    def reset(self, val) -> int:
        if val > 12:
            if val == 0:
                return 12
            else:
                return val - 12
        else:
            return val

    def horizontal(self): # deprecated !!! Do not use >> RELIC

        print("\n",end="\n")
        temp = [] # all bars of different lengths

        for k,v in self.dictionary.items():
            percent = math.ceil(v * 100 / self.total) # round up the value for avoiding the 0

            sb = ''
            for i in range(percent):
                sb += self.visual
            temp.append(sb)


        maximum = max([i for i in self.dictionary.values()])
        high = LRED
        mid = LCYAN
        low = LGREEN
        divider = maximum / 3

        print(f"{standard_distance}{LCYAN}HOUR\t{LCYAN}COUNT\t",end="")
        for i in range(int(divider)): print(f"{low}{self.visual}",end="")
        for i in range(int(divider)): print(f"{mid}{self.visual}",end="")
        for i in range(int(divider)): print(f"{high}{self.visual}",end="")

        print(end="\n\n")


        for idx,k in enumerate(self.dictionary.keys()):
            col = None
            temp_len = self.dictionary[k]
            if temp_len >= divider * 2 : col = high
            elif divider <= temp_len < divider * 2: col = mid
            else: col = low
            print(f"{standard_distance}{col}{self.reset(self.reset(k)+1)}\t{col}{temp_len}\t{col}{temp[idx]}",end="\n")



    def rotated(self, array_2d:list) -> list:
        list_of_tuples = zip(*array_2d[::-1])
        return [list(elem) for elem in list_of_tuples]

    def vertical(self):
        store = [[0]*self.limit for i in range(24)] # initial array for plotting the values <<< MAIN ARRAY >>>
        # horizontal hour and vertical is limit of percent
        for k,v in self.dictionary.items():
            # v is the limit here
            # fill True upto v
            percent = self.limit * v // self.total
            percent = max(percent, 1)
            for i in range(percent): store[k][i] = 1


        # >>> CLORING CODE STARTS >>>
        # for coloring get the lengths of each row and catagorize them
        one_counter = []
        maximum = 0
        for idx,s in enumerate(store):
            tot = s.count(1)
            one_counter.append([tot,idx])
            maximum = max(tot, maximum)


        half = maximum/3

        color_dick = {}
        for o in one_counter:
            if o[0] >= half*2:
                color_dick[o[1]] = LRED
            elif half <= o[0] < half*2:
                color_dick[o[1]] = LYELLOW
            else:
                color_dick[o[1]] = LGREEN

        # >>> COLORING CODE ENDS >>>




        """
        lengths = [] # list of only ones in the list
        for idx,s in enumerate(store):
            total_ones = 0
            for i in s:
                if i==1: total_ones+=1
            if total_ones == 0: total_ones+=1
            lengths.append([total_ones,idx])
        
        lengths.sort(key=lambda x: x[0], reverse=True) # do not need this !!!!
        """


        # rotate 3 times
        r = self.rotated(store)
        r = self.rotated(r)
        r = self.rotated(r)

        for _ in r:
            print(f"{standard_distance}",end="")
            for idx,__ in enumerate(_):
                if __ == 0: print("  ",end="")
                else:
                    print(f'{color_dick[idx]}{self.visual}',end="")

            print(end="\n")

        print(f"{standard_distance}",end="")
        for _ in range(1,13):
            got = _%2==0
            if _ < 10:
                _ = '0'+str(_)
                print(f"{LYELLOW if got else LCYAN}{_}",end="")
            else:
                print(f"{LYELLOW if got else LCYAN}{_}",end="")
        for _ in range(1,13):
            got = _%2==0
            if _ < 10:
                _ = '0'+str(_)
                print(f"{LYELLOW if got else LCYAN}{_}",end="")
            else:
                print(f"{LYELLOW if got else LCYAN}{_}",end="")

        # print(f"{standard_distance}{LCYAN}{self.dictionary}",end="\n")
        nl(2)
        for k,v in self.dictionary.items():
            print(f"{standard_distance}{LCYAN}Hour {k+1}{standard_distance}{LRED}{v} times",end="\n")

"""
Battery info
"""
battery_info = lambda: psutil.sensors_battery()
battery_tree = lambda : [psutil.sensors_battery().secsleft,
                         psutil.sensors_battery().percent,
                         psutil.sensors_battery().power_plugged]

battery_plugged_in_or_not = lambda: [psutil.sensors_battery().power_plugged]
get_current_brightness = lambda: wmi.WMI(namespace='wmi').WmiMonitorBrightness()[0].CurrentBrightness
set_current_brightness = lambda brightness: (wmi.WMI(namespace='wmi').WmiMonitorBrightnessMethods()[0]).WmiSetBrightness(brightness, 0)



def local_ip():
    nl(3)
    i = socket.gethostbyname(socket.gethostname())
    print(f"{standard_distance}{RED}Your local ip is >>> {i}",end="\n")
    nl()


def check_alive():
    # os.system('ping -t 192.168.0.1')
    os.system('cls')
    os.system(r"D:\Python\ASUS\SPEED\raincheck.py")


def pinger():
    gateway = '192.168.1.1'
    try:
        verdict = ping(gateway)
        return str(verdict)
    except:
        return None




extractZip = lambda zipName, destFolder: shutil.unpack_archive(zipName, destFolder)


class FILE_MANAGER:
    """ Uss double backslash and must use backslash at the end of the directory """

    def __init__(self, _dir='.', exception_dir = []):
        self.dir = _dir  # the directory to go into
        self.file_info = []  # the returning array
        self.only_video_files = []
        self.exception_dir = exception_dir # the not to search
        self.list_files_walk()  # auto launch

    def list_files_walk(self):
        """ More optimized code than previous FILE_MANAGER class """
        _counterFile = 0
        """ indexes the file number for later indexing """
        for root, dirs, files in os.walk(self.dir):
            _exception_found = False
            for _ex in self.exception_dir:
                if _ex in root:
                    _exception_found = True
                    break
            if _exception_found is True:
                continue
                """ skip from here """
            for file in files:
                """ for every file """
                _file_name_with_dir = os.path.join(root, file)
                """ Add the separated dirs and filename """
                _extension = file.split('.')[-1]
                """ get the extension of the file """
                _file_size = get_file_size(_file_name_with_dir)
                """ get the file size , uses the same library """

                """ The main created array """
                _constructed = [
                    _file_name_with_dir,  # file name with directory
                    _file_size,  # file size
                    _extension,  # extension
                    file,  # the original filename
                    root,  # the directory
                    _counterFile # the file index
                ]

                """ append to the main (general) array """
                self.file_info.append(_constructed)

                """ append to the video array """
                if _extension in video_formats:
                    self.only_video_files.append(_constructed)

                _counterFile += 1

    def only_video(self):
        """ return the already constrcted array """
        return self.only_video_files


""" Used as a thread """
def idm_problem():
    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 5]
    mess = r"D:\Softwares\IDM\1.png"
    clos = r"D:\Softwares\IDM\2.png"
    while True:
        time.sleep(THREAD_HASH[func][2])
        if THREAD_HASH[func][0] == True:
            try:
                x = clicker(mess,0)
                y = clicker(clos, 1)
                p(f'{standard_distance}[bright_yellow i b]Just closed the irritating popup for you !!! '
                  f'[bright_green]You are welcome')
            except Exception:
                pass
        else:
            thread_terminator(func, func)
            break




# shuts down the computer for you
def turn_off():
    nl(3)
    t = prompt('Enter time >>> ')
    mode = prompt('Enter mode , "r"/"s" >>> ')
    if mode == 's':
        print("Shutting Down ...",end="\n")
    else:
        print("Restarting ...",end="\n")
    os.system(f'shutdown /{mode} -t {t}')
    os.system('pause')


class TEMP: # clear the temp directory 
    def __init__(self):
        self.small = all_file_paths["Local Temp"]
        self.large = all_file_paths['Windows Temp']
        self.l = os.listdir(self.small)
        self.ll = os.listdir(self.large)
        # self.giver()
        self.counter = 0
        self.successful = 0
        #self.rich_comp = False
        self.file_delta_size = [0,0]
        self.rich = []
        
        #self.order = defaultdict(int) # for counting the files

    def execute(self,p):
        try:
            __current_file_size = get_file_size(p)
        except Exception:
            __current_file_size = 0
        
        if __current_file_size == None:
            __current_file_size = 0
        try:
            self.file_delta_size[0] +=  __current_file_size# total
            send2trash(f'{p}')

            console.print(
                f'{standard_distance}{green_circle} [bright_green i b]Deleted [cyan]{extract_filename(p)}')
            self.successful+=1

            # if successful

        except Exception:
            self.file_delta_size[1] += __current_file_size # total
            console.print(f'{standard_distance}{red_circle} [bright_red blink i b]Could not delete [magenta]{extract_filename(p)}')
            self.counter+=1

            # if successful

    def sus(self, filename__) -> None:
        exts__ = ['.exe','.bat','.vbs','.com']
        for ex__ in exts__:
            if ex__ in filename__:
                p(f'{standard_distance}[bright_magenta blink i b]<== W A R N I N G ==> [bright_red]{extract_filename(filename__)}')
    def giver(self):

        # find the size of the directory before cleaning
        __totalSize = get_file_size(self.small) + get_file_size(self.large)
        __initialSizeBeforeCleaning = __totalSize # two dirs altogether
        console.print(f"{standard_distance}Before cleaning -> [bright_magenta i b]{__initialSizeBeforeCleaning} Megabytes ...",end="\n")

        # reads the previous files
        tempPath__ = all_file_paths['Temp File Record']
        read__ = readfile(tempPath__)
        reader__ = {}

        """
        Assign all the items
        """
        for k,v in read__.items():
            reader__[k] = int(v)

        for i in self.l:
            fil = f'{self.small}\\{i}'
            reader__[i] = reader__[i] + 1 if i in reader__ else 1 # increase the counter
            self.sus(fil)
            self.execute(fil)
        for i in self.ll:
            fil2 = f'{self.large}\\{i}'
            reader__[i] = reader__[i] + 1 if i in reader__ else 1
            self.sus(fil2)
            self.execute(fil2)

        __laterSize = get_file_size(self.small) + get_file_size(self.large)
        __deltaSize = __totalSize - __laterSize
        __finalSizeAfterCleaning = __laterSize
        console.print(f"{standard_distance}[bright_green i b blink]{__finalSizeAfterCleaning} Megabytes ...",end="\n")
        console.print(f'{standard_distance}Cleaned {__deltaSize} Megabytes ...')

        pp = PRINTER()
        pp.call("Repeating items ==> ")
        idx__ = 0
        for k,v in reader__.items() :
            if v > 1:
                pp.call(f'{str(idx__).zfill(3)} {str(v).zfill(3)} {k}')
                idx__ += 1 

        write_json(tempPath__, {k:str(v) for k,v in reader__.items()})

        nl(2)
        console.print(F'[bright_yellow i b]{standard_distance}Cleaned {self.file_delta_size[0]:.2f} Megabytes{standard_distance}[bright_magenta b i]Leftover {self.file_delta_size[1]:.2f} Megabytes')
        console.print(f'[blink2 bright_red i]{standard_distance}Unsuccessful {self.counter}')

    


# shows time in more printable fashion
def time_formatter( _seconds : float ) -> list:
    """ formats the time and returns as a printable string """
    __formatted = None
    if _seconds < 60:
        """ already less than a minute """
        __formatted = [ _seconds, 'Seconds' ]
    elif _seconds < 60 * 60:
        """ in minutes """
        __formatted = [ _seconds / 60 , 'Minutes' ]
    elif _seconds < 60 * 60 * 24:
        """ as hours """
        __formatted = [ _seconds / (60*60), 'Hours']

    else:
        """ as days """
        __formatted = [_seconds / (60 * 60 * 24), 'Days']

    __formatted.append(f'{__formatted[0]:.2f} {__formatted[1]}')
    """ precidency error detected """
    return __formatted

# Takes a screenshot of the screen
screenshot = lambda _path : pyautogui.screenshot(_path)

# project specific
def screenshot_browser():

    pics = all_file_paths["Screenshots Folder"]# default directory that stores screenshots
    l = os.listdir(pics) # get the list of all screenshots

    original = all_file_paths["Desktop"] # desktop directory
    already = os.listdir(original) # get all the file names in desktop

    #list_of_files = glob.glob(pics+'\*') # * means all if need specific format then *.csv
    #latest_file = max(list_of_files, key=os.path.getctime)
    #print(f"{latest_file}",end="\n")

    #os.system(f'{pics}\\"{l[-1]}"')
    captured = f'{pics}\\{l[-1]}' # get the last captured file easy to get because its been named according to date and time and all same format .png
    name = 'latest' # default name

    final = [] # duplicate names list

    for i in already: # if there are multiple screenshots
        if name in i:
            final.append(i)

    name = name+str(len(final)) # set a new name according to the length of the list

    desk = f'{all_file_paths["Desktop"]}\\{name}.png' # the ultimate file name that should be named with updatedimage name

    shutil.copy(captured,desk) # finally copy the image


class GLOBAL_GRAPH: # displays the horizontal bar of progress of variables
    # 25 - 09 - 2023
    def __init__(self, dick:dict, limit = 100):
        self.visual = '██'
        self.limit = limit
        self.dictionary = dick # the main dictionary for collecting counter
        self.total = sum([i for i in self.dictionary.values()])
        self.horizontal()

    def filler(self, val,max_len): # returns the values by adding more spacfe after them for easy visibility
        if len(val) < max_len:
            diff = max_len - len(val)
            val = str(val)
            for i in range(diff):
                val+=' '
        return val


    def horizontal(self): # deprecated !!! Do not use >> RELIC

        print("\n",end="\n")
        temp = [] # all bars of different lengths

        for k,v in self.dictionary.items():
            percent = math.ceil(v * self.limit / self.total) # round up the value for avoiding the 0

            sb = ''
            for i in range(percent):
                sb += self.visual
            temp.append(sb)


        maximum = max([i for i in self.dictionary.values()])
        high = LRED
        mid = LCYAN
        low = LGREEN
        divider = maximum / 3

        #print(f"{standard_distance}{LCYAN}HOUR\t{LCYAN}COUNT\t",end="")
        #for i in range(int(divider)): print(f"{low}{self.visual}",end="")
        #for i in range(int(divider)): print(f"{mid}{self.visual}",end="")
        #for i in range(int(divider)): print(f"{high}{self.visual}",end="")

        print(end="\n\n")

        first = max([len(str(i)) for i in self.dictionary.keys()])
        second  = max([len(str(i)) for i in self.dictionary.values()])

        for idx,k in enumerate(self.dictionary.keys()):
            col = None
            temp_len = self.dictionary[k]
            if temp_len >= divider * 2 : col = high
            elif divider <= temp_len < divider * 2: col = mid
            else: col = low
            print(f"{standard_distance}{col}{self.filler(k,first)}\t{self.filler(col,second)}{temp_len}\t{col}{temp[idx]}",end="\n")

'''Prints the dimentions of the terminal'''
terminal_size = lambda : os.get_terminal_size()[0]
def terminal_size_rows_columns():
    _size = os.get_terminal_size()
    # cols rows
    return [_size[0], _size[1]]






import msvcrt

#import getch as gh


def get_key(): # source : stackoverflow.com
    # getch alternative in c programming language
    # first_char = gh.getch()
    first_char = msvcrt.getch()
    if first_char == '\x1b':
        return {'[A': 'up', '[B': 'down', '[C': 'right', '[D': 'left'}[msvcrt.getch() + msvcrt.getch()]
        # up = H
        # down = P
        # left = M
        # right = K
    else:
        return str(first_char)[2:-1]


# creates a menu with the given list of strings with getch() fucntion
class MENU: # only helps with the display
    # arcade game - like menu
    # from getch import getch, pause
    def __init__(self, initials:str, l:list, space_before:int = 2,
        clear_screen:bool = True,
        default:int = 0,
        single_option:bool = True):

        self.initials = initials
        self.l = l
        self.space_before = space_before
        self.clear_screen = clear_screen
        self.default = default
        self.single_option = single_option
        self.idxs = [0]*len(self.l)


    def get_key(self): # source : stackoverflow.com
        first_char = msvcrt.getch()
        if first_char == '\x1b':
            return {'[A': 'up', '[B': 'down', '[C': 'right', '[D': 'left'}[msvcrt.getch() + msvcrt.getch()]
        else:
            return first_char

    def display(self):

        _temp = 0

        while True:
            if self.clear_screen :
                os.system('cls')
            terminal_size = os.get_terminal_size()[0] # get the window size of the terminal

            for _ in range(self.space_before):
                #print(f"",end="\n")
                fast_write('\n')

            for j in self.initials: # display the initials or perticularly the logo
                recenter(terminal_size,j)



            for idx,i in enumerate(self.l):

                beautifications = f'  {i}  '
                diff = (terminal_size - len(beautifications))//2

                for _ in range(diff):
                    #print(f" ",end="")
                    fast_write(' ')


                if idx == self.default :
                    #print(f"{Back.WHITE}{Fore.BLACK}{beautifications}",end="\n")
                    fast_write(Back.WHITE+Fore.BLACK+beautifications+'\n') if self.idxs[idx] == 0 else fast_write(Back.RED+Fore.WHITE+beautifications+'\n')
                else:
                    #print(f"{Back.BLACK}{WHITE}{beautifications}",end="\n")
                    fast_write(Back.BLACK+Fore.WHITE+beautifications+'\n') if self.idxs[idx] == 0 else fast_write(Back.RED+Fore.WHITE+beautifications+'\n')



            key = self.get_key()
            if str(key) == "b'q'":
                break
            elif str(key) == "b'\\r'":
                self.idxs[self.default] = 1
                _temp += 1

            else :
                if str(key) == "b'H'":
                    # up
                    self.default = self.default - 1 if self.default - 1 >= 0 else len(self.l)-1
                elif str(key) == "b'P'":
                    # down
                    self.default = self.default + 1 if self.default + 1 < len(self.l) else 0

            if self.single_option and _temp > 0: break
            else: continue


class MENU_HELPER: # use this instead of MENU class
    # child class of the class menu
    # create an object
    # call grabber()
    # get self.cleanup
    def __init__(self,dir:str):
        self.dir = dir
        self.files = os.listdir(self.dir)
        self.files_with_paths = [i for i in self.files if os.path.isfile(f'{self.dir}\\{i}')]
        self.cleanup = [] # only the active ones
    def grabber(self):
        temp = MENU("",self.files_with_paths,single_option = False)
        temp.display()
        for t,f in zip(temp.idxs, self.files_with_paths):
            self.cleanup.append([t,f,f'{self.dir}\\{f}']) if t==1 else 0


""" Temperatures and Memory usage class """
#get_cpu_temperature = lambda : psutil.sensors_temperatures() # Does not work
def get_cpu_temperature():
    """" Libre Hardware Monitor should be running before using this method """
    __files_dir = os.listdir(all_file_paths['Libre Hardware Monitor'])
    __log_string = 'LibreHardwareMonitorLog'

    pp = PRINTER()
    __log_filename = []
    for i in __files_dir:
        if __log_string in i:
            __log_filename.append(i)
            """ got the log file name """

    """ check for duplicates """
    __log_filename.sort()
    if len(__log_filename) > 1:
        """ Delete the others """
        pp.call(f'Found duplicates {len(__log_filename)} files', 'error')
        for _item in __log_filename[:-1]:
            """ except the last one """
            pp.call(f'Deleting {_item}','specific 1')
            send2trash(f'{all_file_paths["Libre Hardware Monitor"]}\\{_item}')
        pp.call(f'Only left file {__log_filename[-1]} will be used for the temp log', 'specific 3')

    __full_path = f'{all_file_paths["Libre Hardware Monitor"]}\\{__log_filename[-1]}'
    __csv_file = readcsv(__full_path)

    return __csv_file[-1][-4]


get_gpu_temperature = lambda : GPUtil.getGPUs()[0].temperature
cpu_usage = lambda : psutil.cpu_percent(interval=1)
ram_usage = lambda : psutil.virtual_memory()



#NUMBER_EDITOR().processor()


def get_file_path(): # adds the path to temp
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()

    file_path = filedialog.askopenfilename()
    return file_path


def display_file(path_to_file):
    with open(path_to_file,'r+') as f:
        lines = f.readlines()
    for line in lines:
        print(f"{line}",end="\n")

# version 1
def relative_path_from_file(temp:str) -> str:
    return relative_path_from_file_v2(temp)

@lru_cache
def relative_path_from_file_v2(temp:str) -> str:
    def all_index(string:str) -> list:
        idx = None
        for i,j in enumerate(string):
            if j in ['\\','/']:
                idx = i
        return idx

    idx_ = all_index(temp)
    temp = temp[:idx_]
    return temp

""" Its always the same """
@lru_cache
def video_name_formatter(string: str) -> str:
    """ Removes unnecessary certain parts of video name """
    formatted_name = ""
    quality_index = []
    """ Name contains movie quality or not ex. 720p, 1080p"""
    qualities = ['720p', '1080p', '360p', '240p', '480p']
    for q in qualities:
        if q in string.lower():
            quality_index.append(string.lower().index(q))
            break
    try:
        formatted_name += string[:quality_index[0] - 1]
    except Exception as _ex:
        formatted_name = string

    return formatted_name

@lru_cache
def extract_filename(name:str):
    idx = 0
    for i,j in enumerate(name):
        if j in ['\\','/']:
            idx = i
    idx+=1
    return name[idx:]


class LIVE_SEARCH:
    # realtime search a file while typing it
    def __init__(self, l):
        self.l = l # the main array
        #self.lower_case = [i.lower() for i in self.l]
        self.user_input = ''
        self.max_length = 100

    def print_text(self):
        #remaining_chars = (self.max_length - len(self.user_input))*' '
        nl(2)
        print(f"{standard_distance}{self.user_input}",end = "")


    def mathced_words(self):
        global compiled_array
        compiled_array = [[idx,i] for idx,i in enumerate(self.l) if i.startswith(self.user_input)]
        if self.user_input != '':
            for c in compiled_array:
                print(f"{standard_distance}{BLCYAN}{BLACK} {c[1]} ",end="\n")

    def get_user_input(self):
        while True:
            os.system('cls')
            self.main()
            self.print_text() # print the updated user input

            key = get_key()
            if str(key) == "\\r": # breaks while user inputs enter key
                break
            elif str(key) == "\\x08":
                self.user_input = self.user_input[:-1]

            else:
                self.user_input += key
        return compiled_array[0]


    def main(self):
        self.mathced_words()

    # use get_user_input() to start

get_video_info = lambda path_ : get_video_properties(path_) # returns the values in a dictionary

def get_battery_percentage() -> int:
    battery = psutil.sensors_battery()
    plugged = battery.power_plugged
    percent = str(battery.percent)
    #plugged = "Plugged In" if plugged else "Not Plugged In"
    #print(percent+'% | '+plugged)
    return percent


get_username = os.path.split(os.environ["USERPROFILE"])[1]
get_downloads_path = os.path.join(os.path.expanduser('~'), 'Downloads')
get_drives = [f"{d}:\\" for d in "ABCDEFGHIJKLMNOPQRSTUVWXYZ" if os.path.exists(f"{d}:")]



class BATTERY_STATS:
    def __init__(self, uptime, sleep_time = 30):
        self.uptime = uptime # given target time by the user
        self.current_time = str(datetime.now().time()).split('.')[0] # get the current time to subtract it for later
        self.at_that_moment = get_battery_percentage() # battery percentage at that very moment
        self.sleep_time = sleep_time
        self.main() # autorun


    def time_difference(self, time1, time2):

        t1 = datetime.strptime(str(time1), "%H:%M:%S")
        t2 = datetime.strptime(str(time2), "%H:%M:%S")

        delta = t2 - t1
        ms = delta.total_seconds()
        return ms


    def main(self):

        # get the battery status every 30 secs
        while True:
            os.system('cls')
            current_battery = get_battery_percentage()
            rem = int(current_battery) - int(self.uptime)
            print(f"{standard_distance}{LGREEN}Percent remaining {LRED}{bar*rem} {LCYAN}{rem}%",end="\n")
            # if current % reaches the target then subract the time difference
            if str(current_battery) == str(self.uptime):
                now = str(datetime.now().time()).split('.')[0]
                diff = self.time_difference(self.current_time, now)
                print(f"{standard_distance}{LCYAN}Minutes passed {diff/60}",end="\n")
                print(f"{standard_distance}{LYELLOW}Consumed {(int(self.at_that_moment) - int(self.uptime))/diff} percent per minute",end="\n")
                break
            time.sleep(self.sleep_time)


        #print(f"{self.uptime}",end="\n")
        #print(f"{self.current_time}",end="\n")


class STRING_BUILDER:
    # arranges the letters from the text file
    def __init__(self, to_display, realign = False, blink = True, cus = 'bright_cyan'):

        self.all_letters = readfile(all_file_paths['Logo'])
        self.to_display = to_display
        self.realign = realign
        self.cus = cus
        self.rainbow = [
                    '[bright_cyan]',
                    '[bright_red]',
                    '[bright_green]',
                    '[bright_yellow]',
                    '[bright_white]',
                    '[bright_blue]'
                    ]
        self.cy = iter(self.rainbow)

        self.uppercase_letters = [i for i in ascii_uppercase]
        # append some extras
        self.uppercase_letters.append(' ') # space
        self.uppercase_letters.append('.') # dot / full stop
        self.blink = blink
        self.dick = {}

        self.assign() # letter factorization autorun

    def assign(self):
        idx = 0
        temp = []
        for a in self.all_letters:

            if '-END-' not in a:
                temp.append(a)
            else:
                self.dick[self.uppercase_letters[idx]] = []
                self.dick[self.uppercase_letters[idx]].extend(temp)
                temp.clear()
                idx+=1

    def processor(self): # where the main printing happens

        # removed after revision 2
        '''
        lines_to_be_added_before = (os.get_terminal_size()[1] - 20) * '\n'
        fast_write(str(lines_to_be_added_before))
        '''

        sb = "" # the string per line whatever customization is done the main string is this one
        for i in range(6):
            for j in self.to_display:
                sb += self.dick[j][i]
            if not self.realign:
                sb += '\n'
            else:
                if not fancy_print:
                    recenter(terminal_size(),sb,next(self.cy) if self.cus == None else self.cus)
                else:
                    if not self.cus.startswith('rainbow'):
                        console.print(Align(f'[{only_bright_colors()} '
                                            f'{'blink' if self.blink is True else ''}]{sb}', align='center'))
                    else:
                        '''Append the whole string then print with align module of rich'''
                        _temp = ''
                        _length = len(sb)
                        _i = 0
                        """Add sprinkles every alternating color"""
                        while _i < _length:
                            #console.print(f'[{random_color()}]{string[i]}', end='')
                            _alternate0 = "blink" if (_i + i) %2==0 and self.blink is True else ""
                            ''' _i + i because the alternating blink of not every line but every alternating line '''
                            ''' Makes it a lot way cooler '''
                            #_alternate1 = "blink" if _i%2==0 else ""
                            _temp += f'[b {_alternate0} {random_color()}]{sb[_i]}[/]'
                            _i += 1
                        console.print(Align(f'{_temp}', align='center'))
                        #console.print('')

                sb = ""

        print(f"{sb}",end="\n") if not fancy_print else False


def word_animator(word:str):
    letter_delay_animation = .3
    sb = "" # appends letter by letter to make the animation, all the heavylifting is done by the STRING_BUILDER class
    for _ in word:
        sb += _
        nl(3) # lines before the title
        STRING_BUILDER(sb, realign = True).processor()
        time.sleep(letter_delay_animation)
        os.system('cls')


word_banner = lambda word : STRING_BUILDER(word, realign = True).processor()
def sentence_banner(sentence:list):
    for s in sentence:
        STRING_BUILDER(s, realign = True).processor()


def sentence_animator(sentence:list):
    sentence_delay_animation = 1
    for s in sentence:
        os.system('cls')
        word_animator(s) # pass by each word
        time.sleep(sentence_delay_animation)


class CODE_VAULT:
    # used for competitive programming in codeforces
    def __init__(self) -> None:
        self.main_folder = all_file_paths["Code Vault"] # the default directory for code storage
        self.main() # autorun

    def display_files(self):
        self.all_backup_files = sorted(os.listdir(self.main_folder)) # all the previously backup files
        for idx,a in enumerate(self.all_backup_files):
            print(f"{standard_distance}{LCYAN}{idx}\t{a[:-4]}",end="\n")

    def get_user_input(self):
        foo = prompt('Is your code listed above >>> (type no. to copy and type string to add new >>> ',LYELLOW)
        if foo.isnumeric():
            #print(f"You've selected number {foo}",end="\n")
            return [foo,True]
        else:
            #print(f"You've attempted to create a new file",end="\n")
            return [foo,False]

    def main(self):
        while True:
            os.system('cls')
            word_banner('CODE VAULT') # the standalone title display
            if len(os.listdir(self.main_folder)) == 0:
                nl(2)
                recenter(terminal_size(),'You have not saved any files yet')
                nl(2)
            else:
                nl(2)
                self.display_files()
                nl(2)
            foo = self.get_user_input()
            if foo[1]: # if user inputs a number
                final_file_name = f"{self.main_folder}\\{self.all_backup_files[int(foo[0])]}"
                #del_prompt = prompt(f'Delete (1) / Copy (2) >>> ',LGREEN)

                del_prompt = MENU([],['Delete',"Copy"]).display()
                del_prompt = str(int(del_prompt) + 1)

                if del_prompt == '2':
                    file_content = readfile(final_file_name)
                    #print(f"{file_content}",end="\n")
                    pyperclip.copy('\n'.join(file_content)) # copy to clipboard
                elif del_prompt == '1':
                    send2trash(final_file_name)
            else:
                if foo[0] == "" or foo[0] == " ":
                    pass
                else:
                    final_file_name = f"{self.main_folder}\\{foo[0]}.txt"
                    garbage = ""
                    writefile(final_file_name, garbage)
                    os.startfile(final_file_name)


# a transfer script to move newly downloaded movies to external hard drive
def transfer_protocol():
    local_path_C = all_file_paths["Downloads Folder"] # always fixed in any given case default most of the time
    # local_path_D = "D:\\"
    nl(2)
    #sentence_banner(['TRANSFER','PROTOCOL']) # without animation
    recenter_v3('[bright_cyan i b reverse] TRANSFER PROTOCOL [/]')
    master_array = FILE_MANAGER(local_path_C)
    only_video = master_array.only_video()

    ideal_movie_size = 500
    final_list = [i for i in only_video if i[1]>= ideal_movie_size] # seperate the actual movies
    index_array = [] # keeps the index of selected items from the original list

    for idx,f in enumerate(final_list): # only display the names
        pos = f[0].rfind('\\') + 1
        p(f"{standard_distance}[green1 b i]{idx}\t{shortener(f[0][pos:])}")

    nl(1)
    inp = prompt('Enter the index of videos in one line >>> ', 'bright_cyan i b') # the user inputs the choosen videos
    try:
        l = inp.split(' ')
        l = [int(i) for i in l] # these are the indciis of the selected videos

        nl(1)
        print(f"{standard_distance}{LRED}You have selected the following >>> ",end="\n")
        nl(1)

        for i in l:
            pos = final_list[i][0].rfind('\\') + 1
            p(f"{standard_distance}[bright_yellow i b]{final_list[i][0][pos:]}")

        nl(1)
        ans = yesno('Do you wish to continue >>> ')
        nl(1)


        if ans is True:
            for idx,i in enumerate(l):
                print(f"{standard_distance}[bright_red i b]Moving {idx+1}/{len(l)} ...")
                newName = final_list[i][0].rfind('\\') + 1
                shutil.move(f'{final_list[i][0]}','E:\\')
        else:
            print("Error",end="\n")
    except Exception:
        pass


# Vertical graph display from any numbered array
# no coloring
class GRAPH_V2:
    def __init__(self, dataset, gap = ' '):
        self.dataset = dataset
        self.store = []
        self.gap = gap

        # autorun
        self.make_array()
        self.rotation_happens_here()

    def make_array(self):
        MAX = max(self.dataset) # get the largest value from the array
        for idx,d in enumerate(self.dataset):
            temp = []
            diff = MAX - d # the gap between the bar and the point
            for i in range(d):
                temp.append(bar) # append the bar
            for i in range(diff):
                temp.append('  ') # append the space -> previously there was one space instead of two that caused the bug xD
            self.store.append(temp) # finally append the temp array to the main array


    def rotation_happens_here(self):
        r = rotated(self.store)
        r = rotated(r)
        r = rotated(r) # rotate the whole damn thing

        for i in r:
            for _ in i:
                print(f"{_}",end = self.gap)
            print(end="\n")


def boot_time(): # returns the boot time not writes
    r = readfile(f'{LOCAL}\\start_counter.txt') # read the file and add the last time
    boot_ = (r[-1].split(' ')[1]).split('.')[0]
    return boot_

def uptime(boot_): # gets the boot time and calculates the time difference by subbtracting
    current_ = (str(datetime.now()).split(' ')[1]).split('.')[0]
    start_time = boot_
    end_time = current_
    t1 = datetime.strptime(start_time, "%H:%M:%S")
    t2 = datetime.strptime(end_time, "%H:%M:%S")
    delta = t2 - t1
    return delta.total_seconds() / 3600



def get_window_title():
    try:
        return pyautogui.getActiveWindowTitle() # get the title of the mp4 file
    except Exception as _e:
        p(f'{standard_distance}[bright_red i b]{_e} occured')


# https://www.youtube.com/watch?v=O76lnYFvbTU&t=35s
def bandwidth_monitor():

    last_received = psutil.net_io_counters().bytes_recv
    last_sent = psutil.net_io_counters().bytes_sent
    last_total = last_received + last_sent

    while True:
        bytes_received = psutil.net_io_counters().bytes_recv
        bytes_sent = psutil.net_io_counters().bytes_sent
        bytes_total = bytes_received + bytes_sent

        new_received = bytes_received - last_received
        new_sent = bytes_sent - last_sent
        new_total = bytes_total - last_total

        mb_new_received = new_received / 1024 / 1024
        mb_new_sent = new_sent / 1024 / 1024
        mb_new_total = new_total / 1024 / 1024

        #print(f"{mb_new_received} {mb_new_sent} {mb_new_total}",end="\n")
        yield mb_new_received


        last_received = bytes_received
        last_sent = bytes_sent
        last_total = bytes_total


        #time.sleep(1)


def wifi_name(): # returns all the wifi ssids
    wifi = subprocess.check_output(['netsh', 'WLAN', 'show', 'interfaces'])
    data = wifi.decode('utf-8')
    neat = data.split(' ')
    k = neat.index('Profile')
    idx = neat[k+17]
    return idx


def restart_connection(): # reconnects the wifi with the most frequently used ssid
    wifi = wifi_name()
    t = prompt('Enter time (seconds) >>> ')
    nl(4)
    if t == 'None' or t=='0' or t=='' or t==' ':
        subprocess.check_output(['netsh','wlan','connect',wifi])
    else:
        idx = 1
        while True:
            try:
                subprocess.check_output(['netsh','wlan','connect',wifi])
                print(f"{standard_distance}{LGREEN}Reconnected {idx} times",end="\n")
                time.sleep(int(t))
                idx+=1
            except:
                break


def current_time(): # returns the time in a list format
    t = str(datetime.now()).strip().split(' ')
    l = [t[0][8:10],t[0][5:7],t[0][:4],t[1][:2],t[1][3:5],t[1][6:8]]
    return l

# the function to calculate the days between start and end of p+
def f_counter(): # do not need anywhere else
    l = current_time()
    a = datetime(int(l[2]), int(l[1]), int(l[0]), int(l[3]), int(l[4]), int(l[5]))
    b = datetime(2023, 12, 24, 3, 30, 0) # fixed time
    c = a - b
    return c


# gets the command line arguments and executes in the browser
def search_engine( string : str ) :
    if string.startswith('yt '):
        # youtube search -> starts with yt
        webbrowser.open(f"https://www.youtube.com/results?search_query={string[3:]}")
        return 'youtube'
    elif string.startswith('i '):
        # google images -> starts with a iat front of the string
        # &udm=2
        words = string.split(" ")
        new_string = "+".join(words[1:])
        webbrowser.open(f"https://www.google.com/search?q={new_string}&udm=2")
        return 'images'
    # https://fmoviesz.to/filter?keyword=the+boys
    elif string.startswith('f '):
        # google images -> starts with a iat front of the string
        # &udm=2
        words = string.split(" ")
        new_string = "+".join(words[1:])
        webbrowser.open(f"https://fmoviesz.to/filter?keyword={new_string}")
        return 'fmovies'
    else:
        # just a simple google search
        words = string.split(" ")
        new_string = "+".join(words)
        webbrowser.open(f"https://www.google.com/search?q={new_string}")
        return 'google'


open_folder = lambda path : os.startfile(f"{path}")


def image_text_detect(_path) -> str:
    """
    import easyocr
    reader = easyocr.Reader(['en'])

    result = reader.readtext(_path, detail=0)
    return result

    """
    #---------------------- Problem was the tesseract path ----------------------------- #
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    return pytesseract.image_to_string(Image.open(_path))


def hold_on():
    if not fancy_print:
        nl()
        print(f"{standard_distance}{LGREEN}Press any key to contiue 👍",end='')
    else:
        console.print(Align(f'[{random.choice(rich_colors)} i b blink reverse]'
                            f' Press any key to contiue 👍 [/]{standard_distance}{standard_distance}',
                            align="right"), end='')
    #os.system("pause")
    x = msvcrt.getch() # used instead of pause
def group_creator_old(names:list, rich_comp = False, num_toggle = False):

    display_dick = defaultdict(list) # the full names
    dick = defaultdict(list) # the unique keywords containing only the matched keyords
    """ Make unique hashes """
    _hash = 0 # for appending rather than color
    for name in names:
        name = str(name)
        idxs = [
            name.index('.') if '.' in name else None,
            name.index('-') if '-' in name else None,
            name.index(' ') if ' ' in name else None
        ]
        #_found = None
        if idxs != [None,None,None]:
            try:
                # one element left
                for i in range(2): idxs.remove(None)
                _name = name[:idxs[0]]
                dick[_name].append(name)
                display_dick[name].append(_name)
            except:
                _name = name[:min(idxs)]
                #splitted.add(_name)
                dick[_name].append(name)
                display_dick[name].append(_name)

        else:
            '''
            Added later on
            '''
            #pass
            '''Those who have single name like - folder -'''
            dick[name].append(name)
            display_dick[name].append(name)

    fresh_dick = defaultdict(str)
    for k,v in dick.items():
        if num_toggle is False:
            """ will be adding colors"""
            v.append(random_color()) if not rich_comp else v.append(only_bright_colors())
        else:
            v.append(_hash)
            _hash += 1
    for k,v in display_dick.items():
        fresh_dick[k] = dick[v[0]][-1]

    return fresh_dick

def group_creator(_list:list | tuple, num_toggle = False, _debug = False):
    if type(_list) == list:
        _list = tuple(_list)
    return group_creator_assistant(_list, num_toggle, _debug)


""" New and improved - 2024.08.01 - A successor of group_creator_old """
@lru_cache
def group_creator_assistant(_list:tuple, num_toggle = False, _debug = False):
    _list = list(_list)
    _list.sort(key = lambda x: len(x), reverse=True)
    """ sort the list to the highest string length for more easy adjustment """
    __whole_words_array = [[i,''.join(split_characters(i))] for i in _list]
    """ already split words and combined """
    __length = len(_list) # length of main list
    idx = 0

    """
    Additional argument for the length of the string should not match the length of the negative split
    """
    __sub = 0 # the error avoider

    _new_list = defaultdict(list) # for the same category
    _found = defaultdict(int) # for marking

    while idx < __length:

        """ split the string to its original size """
        __string = split_characters(_list[idx])
        __string_length = len(__string)
        _end = -1
        if _list[idx] not in _found.keys():
            while True:
                try:
                    """ start with the largest string , then proceed to the smaller ones """
                    """ reduce the array """

                    """ loop from the next array """
                    _counter = 0
                    for _item in __whole_words_array:
                        __main_string = ''.join(__string[:_end])
                        __string1 = _item[1]
                        if __main_string in __string1:
                            _counter += 1
                            """ mark the string to be done """
                            if _item[0] not in _found.keys():
                                _found[_item[0]] = _item[1]
                                _new_list[_list[idx]].append(_item[0])



                    """ decrease the array size """
                    _end -= 1
                    """ if the the value becomes too small then reset """
                    if abs(_end) >= __string_length - __sub: # must be at least 2 words long
                        """ cause of error """
                        _end = -1
                        break

                    """ IMPORTANT """
                    """ if the _counter of matched string is more than 2 that means its a match """
                    """ No need to decrease the string , probably """
                    if _counter > 2:
                        _end = -1
                        break

                except IndexError:
                    _end = -1
                    break
        idx += 1


    """ added line for debug """
    if _debug is True:
        return _new_list
        """ return already """


    if num_toggle is True:
        """ assign the keys as a list """
        __store = defaultdict(str)
        _idx = 0
        for _key, _value in _new_list.items():
            for _v in _value:
                __store[_v] = _idx
            _idx += 1
    else:
        """ assign random color to each list key """
        __store = defaultdict(str)
        for _key, _value in _new_list.items():
            _rand = only_bright_colors()
            for _v in _value:
                __store[_v] = _rand

    return __store


""" For all types of lists """
@dataclass      
class ROW_DECORATOR:
    '''
    def __init__(self,store:list, alternate=True, first=LCYAN, second=LGREEN, last=LYELLOW, wrap=True, cleanup= True):
        self.store = store
        self.alternate = alternate
        self.first = first
        self.second = second
        self.last = last
        self.choice = None
        self.wrap = wrap
        self.cleanup = cleanup# clean the file directory
    '''
    store : list
    alternate : bool = True
    first : str = '[bright_cyan]'
    second : str = '[bright_green]'
    last : str = '[bright_yellow]'
    choice : str = None
    wrap : bool = True
    cleanup : bool = True # clean the file directory
    group_coloring : bool = False



    def display(self):
        nl(2)
        if len(self.store)==0:
            nl()
            print(f"{standard_distance}{LYELLOW}The list is empty !!!")
            nl()
        else:
            #print(self.store)
            if self.group_coloring:
                dick = group_creator([extract_filename(i) for i in self.store])
            if self.alternate:
                for idx,res in enumerate(self.store):
                    res = extract_filename(res) if self.cleanup else res
                    r = shortener(res, 100) if self.wrap else res
                    _color = f"{'[yellow]' if not self.group_coloring else str(dick[res])}"
                    if idx% 2 == 0: # coloring
                        if not fancy_print:
                            print(f"{standard_distance}{self.last}{idx}\t{self.first}{r}")
                        else:
                            try:
                                '''Main coloring happens here'''
                                console.print(f"{standard_distance}[{_color} i b]{idx}\t{r}")
                            except Exception as e:
                                p(f'[bright_magenta i b]Exception {e}')
                    else:
                        if not fancy_print:
                            print(f"{standard_distance}{self.last}{idx}\t{self.second}{r}")
                        else:
                            try:
                                '''Main coloring happens here'''
                                console.print(f"{standard_distance}[{_color} i b]{idx}\t{r}")
                            except Exception as e:
                                p(f'[bright_magenta i b]Exception {e}')
            else:
                for idx,r in enumerate(store): # same coloring
                    if not fancy_print:
                        print(f"{standard_distance}{self.last}{idx}\t{second}{r}")
                    else:
                        try:
                            console.print(f'{standard_distance}[yellow]{idx}\t[violet i]{r}')
                        except Exception as e:
                            p(f'[bright_magenta i b]Exception {e}')

            nl(1)

    def prompt(self):
        x = prompt(f">>>{standard_distance}")
        if x ==  "" or x == " ":
            pass
        else:
            self.choice = x


    def execute_file(self):
        os.startfile(f"{self.store[int(self.choice)]}") # execute


    def execute_path(self):
        os.startfile(f"{relative_path_from_file(self.store[int(self.choice)])}")




def table_creator(table:list, headers:list = [], space_before = 0,
    style = "plain", numalign = 'left', stralign = "left", colalign = "left", floatfmt=".4f"):
    # rounded_outline
    tabulate.PRESERVE_WHITESPACE = True
    table = list(table)

    for t in table:
        for i in range(space_before):
            t.insert(0,'')
            #pass


    print(f'{tabulate(table, headers, tablefmt=style)}')



"""
gets all files inside a directory
"""
def get_all_files(directory):
    path = Path(directory)
    return [str(file) for file in path.rglob("*") if file.is_file()]


@dataclass
class Advanced_Drive_Filter:
    def __init__(self):
        self.dir = 'E:'
        self.store = FILE_MANAGER(self.dir).file_info

    def display(self):
        temp = ROW_DECORATOR(self.store)
        temp.display()

class ToDoList:
    def __init__(self, filename):
        self.filename = filename
        self.dick = readfile(self.filename)
        self.dick_final = {k: v for k, v in sorted(self.dick.items(), key=lambda item: item[1])}
        self.store = []

    def display(self):
        ROW_DECORATOR(self.store).display()

    def organizer(self):
        for k,v in self.dick_final.items():
            self.store.append(v)

class VideosByYear:
    def __init__(self, dir:str, start =  1990, end = 2024):
        self.dir = dir
        self.start = start
        self.end = end
        self.all_videos = FILE_MANAGER(self.dir).file_info
        self.dick = {k:[] for k in range(self.start, self.end+1)}

        self.store = []
        self.without = []

    def assembler(self):
        for i in self.all_videos:
            flag = False
            for j in self.dick.keys():
                if str(j) in i[0]:
                    self.store.append([j,i[0]])
                    flag = True
                    break
            if not flag:
                self.without.append(i)


class LOCATOR:
    def __init__(self, string:str, target_dir:str):
        self.target_dir = target_dir # the directory to search
        self.all_files = FILE_MANAGER(self.target_dir).file_info
        self.string = string
        self.idxs = []

    def search(self):
        for _idx,i in enumerate(self.all_files):
            if self.string.lower() in i[0].lower():
                self.idxs.append(_idx)


'''

It gets implemented everywhere

'''
import keyboard

# the latest module to wait for user input rather than get key
read_keyboard = lambda : keyboard.read_key()



def movie_trailer():
    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 0]
    store = deque([],maxlen=10)

    while True:
        if THREAD_HASH[func][0] == True:
            try:
                s = pyperclip.paste()
                k = keyboard.read_key()
                store.append(k)
                result = '_'.join(list(set(store)))
                #print(result)
                perm = ['esc_ctrl_c','c_esc_ctrl','ctrl_esc_c','esc_c_ctrl']
                if result in perm :
                    search_engine(f'yt {s} trailer')
                    store.clear()
                    #yield f'Just searched for {s}'
                else:
                    pass
            except Exception as e:
                project_printer(f'{LRED}{e}')
        else:
            thread_terminator(func, func)
            break



def how_fast(function):
    def wrapper(**args):
        start = time.time()
        __func = function(**args)
        end = time.time()
        p(f'[green1 i b]Time taken {end-start} seconds')
        return __func
    return wrapper



""" this module is ok on tests """
from pynput.keyboard import Listener


class KEYLOGGER:
    def __init__(self, bound = False, length = 10):
        self.bound = bound
        self.length = length
        self.keystrokes = deque([], maxlen = self.length)
        self.listener = Listener(on_press=self.on_press)
        self.flag = False

        self.func = current_class_name(__class__)
        THREAD_HASH[self.func] = [True, True, 0]
    def on_press(self, key) :
        try: k = key.char  # single-char keys
        except: k = key.name  # other keys
        self.keystrokes.append(k)

    def single(self):
        self.listener.start()  # start to listen on a separate thread
        while THREAD_HASH[self.func][0] is True:
            if len(self.keystrokes) == 1: break
        self.listener.stop()

    def multiple(self):
        self.listener.start()  # start to listen on a separate thread
        while THREAD_HASH[self.func][0] is True:
            if self.flag == True:
                self.listener.stop()
                break
        thread_terminator(self.func, self.func)


def youtube_grabber(url: str): # returns the name and video length of the youtube video given the url
    video = url
    yt = YouTube(video)  ## this creates a YOUTUBE OBJECT
    video_length = yt.length
    name = yt.title
    return name, video_length

def get_current_window_url(): # returns the current window url of google chrome
    app = Application(backend='uia')
    app.connect(title_re=".*Chrome.*")
    element_name = "Address and search bar"
    dlg = app.top_window()
    url = dlg.child_window(title=element_name, control_type="Edit").get_value()
    return url





def youtube_shorts():
    filename = all_file_paths['Shorts']
    time.sleep(5) # time for switching to the chrome window
    #global _breakpoint
    _breakpoint = [False] # stores either the user has interrupted the automation or not
    pressed_key = [None] # keyboard input

    def _keylogger():
        while True:
            y = KEYLOGGER()
            y.single()
            # _x.pop()
            x = y.keystrokes[0]
            if x == 'space':
                # not the same as before
                if pressed_key[-1] == x:
                    pressed_key[-1] = None
                else:
                    pressed_key[-1] = x
            else:
                pressed_key[-1] = x
                _breakpoint[0] = True # the user has pressed other keys (probably up or down arrow)
            #print(f'Keyboard input is {x} and Pressed key is {pressed_key}')

    def _online(): # checks the time for a function execution and returns the delay in seconds
        _start = time.time()
        url = get_current_window_url()
        name, video_length = youtube_grabber(url)
        _end = time.time()
        return name, video_length, round(_end - _start)

    pyautogui.press('down')
    time.sleep(1)
    pyautogui.press('up')


    _k = assistant(_keylogger) # starts the thread of keylogging of the userr
    _k.start()

    _master = True
    while _master == True:
        # check the thread
        if _breakpoint[0] == True:
            _breakpoint[0] = False
            #continue
        else:
            x = _online()
            print(x)
            _countdown = x[1] - x[2]
            dick = readfile(filename); dick[str(datetime.now())] = x
            write_json(filename, dick)
            while _countdown > 0:
                if pressed_key[-1] == None:
                    time.sleep(1)
                    _countdown -= 1
                elif pressed_key[-1] == 'q':
                    _master = False; #_k.join() # stop the thread;
                    break
                elif pressed_key[-1] == 'space':
                    print(f'f{LRED}Waiting ...', end='\r', flush=True)

                elif pressed_key[-1] == 'down' or pressed_key[-1] == 'up' : break

            if _breakpoint[0] == False: pyautogui.press('down')
            pressed_key[-1] = None
        #x = youtube_grabber("https://www.youtube.com/shorts/CKn31ITLZJM")
        #print(x)

class MEMORY:  # memory optimizer
    def __init__(self, func):
        self.func = func  # the main function
        self._memory = {}  # the actual memory

    def _wrap(self, args):
        try:
            _check = self._memory[args]
            return f'already {_check}'  # already stored ans
        except Exception:
            _ans = self.func(args)
            self._memory[args] = _ans
            return _ans  # newly generated ans




class DATA_ANALYZER:
    def __init__(self, filename):
        self.filename = filename
        self._temp = readfile(self.filename)
        self.dick = defaultdict(int)

    @lru_cache(maxsize=20)
    def query_filter(self,value: str):
        # find out a elements of specific keyword in an array
        filtered_array = filter(lambda x: value.lower() in x.lower(), map(str, self._temp))
        self.display(list(filtered_array), value)

    def display(self, array:list, value:str):
        length = len(array)
        for i in array:
            words = i.split(' ')
            for w in words:
                if value.lower() in w.lower():
                    print(F'{LCYAN}{w}', end=' ')
                    #_temp.append(F'{LCYAN}{w}', end=' ')
                else:
                    print(f'{LGREEN}{w}', end=' ')
                    #_temp.append(f'{LGREEN}{w}', end=' ')
            print()

        print(f'\nTOTAL {LYELLOW}{length} items.')
        #return _temp


    def oscillator(self, limit = 0):
        # returns the frequency of the words in the file
        for i in self._temp:
            # every item
            words = i.split(' ')
            for w in words:
                self.dick[w.lower()]+=1

        _toDelete = []
        for k in self.dick.keys():
            if self.dick[k] <= limit:
                _toDelete.append(k)

        for _it in _toDelete:
            del self.dick[_it]

def browsing_history():
    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 5]

    _history_file = all_file_paths['Browsing History']
    _store = []

    #from functools import lru_cache
    #@lru_cache(maxsize=15)
    def _checker(string:str) -> bool:

        if string in _store: return False
        else:
            _store.append(string)
            return True

    while True:
        time.sleep(THREAD_HASH[func][2])
        if THREAD_HASH[func][0] == True:
            try:
                #_history_file = f'{LOCAL}\\Vault\\history.txt'
                _win = get_window_title()
                _flag = _checker(_win)
                if _win.endswith('Google Chrome'):
                    if _flag == False: # already in the history
                        continue
                    else:
                        with open(_history_file,'a') as f:
                            f.write(str(datetime.now())+' '+_win+'\n')

            except Exception as e:
                print(f'{LRED}{e}')
        else:
            thread_terminator(func, func)
            break


def fifa():
    _path = all_file_paths['Fifa Settings']
    with open(_path, 'r') as f:
        lines = f.readlines()
    _store = []
    for line in lines:
        #console.print(f'[bright_green i b]{line[:-1]}')
        _term = list(line[:-1].split("="))
        _store.append(_term)
        #print(_term)

    table = Table(
        expand=True,
        style='bold bright_green',
        #box=box.SIMPLE,
        title=None,
        caption=None,
        show_edge=True,
        show_header=True,
        header_style='bold i bright_white blink',
        title_style='bright_green',
        caption_style='i bold bright_red',
        row_styles=None  # ['dim','']
    )

    table.add_column("Setting", justify="right", style="bright_cyan i b", no_wrap=True)
    table.add_column("Toggle", style="bright_yellow i b")
    #table.add_column("Box Office", justify="right", style="green")

    for s in _store:
        #print(s)
        try:
            table.add_row(s[0], s[1])
        except IndexError as e:
            p(f'{standard_distance}[bright_red i b u]{e} occured for [bright_green]{s}')

    console.print(Align(table, align='center'))


def todo(_todo_path:str, string:str):
    dick = readfile(_todo_path) # the dictionary
    # delete when number is entered
    #console.log(f'{dick[str(string)]}')
    #hold_on()
    flag = str(string) in dick.keys()
    if flag:
        _key = dick[str(string)]
        #p(f'[i b bright_green]Found the item - [s bright_red blink]REMOVING')
        #console.print(f'{standard_distance}Do you want to delete {_key} ??? ', end = ' ')
        #_inp = input()
        #if _inp in ['Y','y']:
        pyperclip.copy(dick[str(string)])
        del dick[str(string)]
            #del dick[str(int(string)+1)]

        #p(dick)
    else:
        if len(dick)!= 0:
        #p(f"[blink b i bright_yellow]Adding new item - [/][bright_cyan]{string}")
            _keys = max(int(i) for i in dick.keys())
            #print(_keys)
            dick[str(_keys+1)] = string
        else:
            dick[str(1)] = string

    _dick2 = {}
    for i,j in zip(range(len(dick)), dick.values()):
        _dick2[str(i)] = str(j)
    #hold_on()
    write_json(_todo_path, _dick2)



def todo_v2():
    """
    22 - 07 - 2024
    A method with various functionalities
    """

    def _input_hash() -> list:
        """ The input tree """
        """ The input will be returned as a list containing the created time, the input and completion toggle"""
        _temp = [str(datetime.now())]
        """Just print a line for the asthaetics"""
        p('')
        _temp.append(prompt("[bright_yellow i b]Enter Task [reverse] "
                            "Movie / Programming / Video / q [/reverse] >>> "))
        _temp.append(False) # The mark toggle of task
        return _temp

    def _readfile_properly(_file:dict):
        """ Make the dictionary to a list"""
        from algo import dic_to_list
        _store = dic_to_list(_file)
        return _store

    def _display(_list0:list):
        """ The display method of """

        def _color_picker(string:str):
            """In the catagory"""
            string = string.lower()
            if 'important' in string: return [f'reverse {random_color()} blink2', True]
            elif 'video' in string or 'youtube' in string: return ['bright_red', True]
            elif 'program' in string or 'python' in string: return ['green1', True]
            elif 'movie' in string: return ['deep_pink1',True]
            else:
                """Not in category"""
                return [f'{random_color()}',False]

        """ New list for sorting the values according to their created date-times """
        _list = [i for i in _list0 if i[1][1] is False]
        _list.sort(key=lambda x: str(x[0]))


        """ Calculations for Stats """
        _total_tasks = len(_list0)
        _completed_tasks = len(_list)
        _completion_rate = 100 - (_completed_tasks * 100 / _total_tasks)

        p('\n')
        console.print(
            Align(Panel(f'[bright_yellow b]Total = {_total_tasks} | '
                    f'[green1]Remaining = {_completed_tasks} | '
                    f'[bright_cyan]Completion Rate {_completion_rate:.2f}'), align='center'
              ))

        """ The main array that will be used as the final list for table creation """
        _tab = []

        for idx,l in enumerate(_list):
            """
            Has two values
            First sort it
            replace the first with nums
            """
            _task = l[1][0] # get the desired color for the current string
            _ret = _color_picker(_task)
            """ Color the specific string according to their theme and others by random glitter """
            _final_string = f'[{_ret[0]}]{_task}' if _ret[1] is True else blinker(_task)
            _tab.append(_final_string)
        try:
            """ Main table creation happens here """
            _a = RICH_TABLE_CREATOR(_tab, len(_tab),
                                    border_style = "bright_black b",
                                    box_picker = box.ROUNDED,
                                    num_side='left',
                                    string_style = 'b i',
                                    num_style = 'b i'
                                    ).assign_values()

            """ Print some lines before the table to look more elegant """

            console.print(Align(_a, align='center'))

        except Exception:
            console.print(Align(Panel('The list is empty !!!'), align='center'))

        finally:
            """ returns the list for later use """
            return _list


    def _validator(_store,_list, _file):
        """ _store = all tasks """
        """ _list = fresh input """
        if _list[1] == '':
            """ If the prompt is empty """
            p(f'{standard_distance}[white i b]Please enter something !')
        elif _list[1].isnumeric():
            _response = prompt(f'[bright_red i b]Delete [red on white reverse] '
                               f'{_store[int(_list[1])][1][0]} [/red on white reverse] ? >>> ')
            if _response in ['Y','y']:
                """ Toggle the task """
                _file[_store[int(_list[1])][0]][1] = True
        else:
            """ Make a new task with toggle, make False """
            _file[_list[0]] = [_list[1],_list[2]]
        write_json(all_file_paths['ToDo'], _file)

    while True:
        _file = readfile(all_file_paths['ToDo'])
        _to = _readfile_properly(_file)
        _list = _display(_to)
        x = _input_hash()
        if x[1] == 'q':
            break
        _validator(_list, x, _file)
        os.system('cls')

def intro_skipper():
    _img = f"{LOCAL}\\images\\skippers\\"
    _intros = os.listdir(_img)
    while True:
        for _image in _intros:
            _store = _image[:-4].split(' ')
            to_click = f"{_img}{_store[0]}"
            _secs = int(_store[1])
            try:
                clicker(_img + _image, 1, accuracy =.6)
                #time.sleep(1)
                for i in range(_secs):
                    pyautogui.press('right')
                p(f'[green i b blink]Clicked on {to_click}')
                #p('clicked')

            except:
                #p('passing')
                continue


class MANUAL_FILE_HANDLER:
    def __init__(self, direc, MAX_LEN = 10, explicit_flag = True, exclude_folders = True):
        self.dir = direc
        self.exclude_folders = exclude_folders
        self.all_files = [i for i in os.listdir(self.dir) if os.path.isfile(f'{self.dir}\\{i}')] if self.exclude_folders else os.listdir()
        self.dick = {}
        self.MAX_LEN = MAX_LEN
        self.del_array = []
        self._flag = False
        self.explicit_flag = explicit_flag
        #self.unique = set()

    def _add_values(self):
        for filename in self.all_files:
            # file_name : [full_path, get_size, _flag]
            _full_path = self.dir + '\\' +filename
            _size = get_file_size(_full_path)
            _temp = [_full_path, _size, False]
            self.dick[filename] = _temp
            #self.unique = set()

    def _catagorizer(self): # not properly working
        for i in self.all_files:
            #if self.dick[i][2] == False:
            if i not in self.unique:
                self.unique.add(i)
                _temp_i = i[:self.MAX_LEN] if len(i) >= self.MAX_LEN else i
                for k in self.all_files:
                    #if self.dick[k][2] == False and str(i) != str(k):
                    if k not in self.unique:

                        #p([i,k])
                        _temp_k = k[:self.MAX_LEN] if len(k) >= self.MAX_LEN else k
                        _m = fuzz.partial_ratio(_temp_i, _temp_k)
                        if _m >= 90:
                            self.dick[k][2] = True
                            self.dick[k].append(_m) # v[3]
                            self.dick[k].append(only_bright_colors()) # v[4] -> color
                            self.dick[k].append(k)

    def _display(self):
        """
        _t = RICH_TABLE_CREATOR([(shortener(i)) for i in self.all_files],
                                len(self.all_files),
                                box_picker=box.SIMPLE,
                                string_style="bright_yellow i b",
                                #column_align='right',
                                num_style='i b magenta',
                                num_side='left'
                                )
        k = _t.assign_values()
        """


        k = group_creator(self.all_files)
        #k = group_creator(filtered_list, rich_comp=True)
        #p(filtered_list)
        #p(k)
        if self.explicit_flag:
            _store = explicit_video_sperator(self.all_files)
            for j,i in enumerate(_store):
                if i in k.keys():
                    p(f'{standard_distance}[{k[i]} i]{j}\t{shortener(i)}')
                else:
                    p(f'{standard_distance}[bright_red i]{j}\t{shortener(i)}')
        else:
            for j,i in enumerate(self.all_files):
                p(f'{standard_distance}[{k[i]} i b]{j}\t{shortener(i)}')
                #pass


    def _user_input(self):

        while not self._flag:
            p("")
            x = prompt('d (Delete) / e (Execute) / t (Toggle) / q (Quit) >>> ')
            _string = x.split(' ')
            # open and delete
            # open should have one argument
            # del should have multiple arguments
            # differentiate by first string in the string
            to_focus = _string[1:]
            if _string[0].lower() == 'd':
                # delete operations
                if '-' not in to_focus:
                    self.del_array.extend(map(int, to_focus))

                else:
                    self.del_array.extend([i for i in range(int(to_focus[0]),int(to_focus[-1])+1)])
                self.del_array = list(set(self.del_array))
                p(f'{standard_distance}[i u bright_green]Waiting for confirmation {" ".join(map(str, self.del_array))}')
            elif _string[0].lower() == 'e':
                self._flag = True
            elif _string[0].lower() == 't':
                self.explicit_flag = False if self.explicit_flag else True
                self._display()

            elif _string[0] == 'q':
                break
                exit()



    def _execute(self):
        for i in self.del_array:
            try:
                _final_name = self.dick[self.all_files[int(i)]][0]
                send2trash(f'{_final_name}')
                p(f'{standard_distance}[bright_red i b]{i} [bright_magenta i b o]{extract_filename(_final_name)} DELETED 🥳')
            except Exception as e:
                p(f'{e} Occured')

def manual_file_handler():
    _path = r'C:\Users\miraj\Downloads'
    array = [i for i in os.listdir(_path) if os.path.isdir(f'{_path}\\{i}')]

    _menu = MENU('', array)
    _menu.display()
    idx = _menu.default
    _dir = _path + '\\' + array[idx]
    m = MANUAL_FILE_HANDLER(_dir)
    m._add_values()
    m._display()
    m._user_input()
    m._execute()



def keyword_searcher():
    _store = readfile(all_file_paths['Browsing History']) # the search history of chrome only search
    ''' The search history of the terminal is reflected in the browser, so no nned to import that'''
    _ex = readfile(all_file_paths['Explicit Keywords'])
    _counter_ = 0
    _total = 0
    for s in _store:
        ex_flag = False
        for e in _ex:
            if e in s:
                ex_flag = True
                break
        if ex_flag == True:
            _counter_ += 1
        _total += 1

    _percent = percent_calcualtor(_total, _counter_)
    p(f'{standard_distance}[red on white i b blink]Explicit Keywords {_percent:.2f}%\n')
    while True:
        _query = prompt('[i b blink]Search Query >>> ')
        #_store2 = filter(lambda x: i in x.lower() for i in _query,_store)
        #_store2 = fuzz.token_set_ratio()
        _store2 = []
        if len(_query) == 0: break # previously was continue for skipping the value rather than breaking the loop
        _seperated = _query.split(' ')
        for i in _store:
            _flag = False
            for s in _seperated:
                if s.lower() in i.lower():
                    pass
                else:
                    _flag = True
                    break
            if not _flag:
                _store2.append(i)


        _counter = 0
        for i in _store2:
            #p(f'{standard_distance}{i}')
            console.print(f'{standard_distance}{underliner(i, _query.split(' '))}')
            _counter+=1

        p(f'{standard_distance}[blink bright_yellow i b]{_counter} [/]items found out of {_total}\n')

def brightness_controller():
    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 2]
    _raincheck = {
        'plugged_in' : 90,
        'on_battery' : 50
    }
    _user_ = 0
    while True:
        time.sleep(THREAD_HASH[func][2])
        if THREAD_HASH[func][0] == True:
            #_connected = battery_plugged_in_or_not()
            _connected = battery_tree()[0] # returns -2
            _current = get_current_brightness()
            if _connected == -2:
                if _current == _raincheck['plugged_in']:
                    #p(f'Already at {_raincheck['plugged_in']}')
                    pass
                else:
                    p(f'[bright_yellow i b]Brightness adjusted by {abs(_raincheck['plugged_in'] - _current)}% to'
                      f' {_raincheck['plugged_in']}% for better user experience')
                    set_current_brightness(_raincheck['plugged_in'])
                    _user_ += 1

            else:
                if _current == _raincheck['on_battery']:
                    #p('Already')
                    pass
                else:
                    p(f'[bright_yellow i blink b]Brightness adjusted by {abs(_raincheck['on_battery'] - _current)}%'
                      f'for optimized battery life and user experience')
                    set_current_brightness(_raincheck['on_battery'])
                    _user_ += 1
            if _user_ >= 3:
                p('[bright_cyan i b]Are u a child ? Why are you tempering with it ? [blink reverse] JUST LEAVE IT ')
                _user_ = 0
        else:
            thread_terminator(func, func)
            break

def alphabetic_paint(_list: list):
    dick = {i: [random_color()] for i in ascii_lowercase}
    for i in _list:
        dick[i[0].lower()].append(i)
    _final = []
    for k, v in dick.items():
        if len(v) > 1:
            for i in v[1:]:
                _final.append(f'[{v[0]!s}]{i}')
    return _final

# all_process.sort()



def process_terminator():
    while True:
        all_process = set(get_running_process())
        #ADVANCED_DISPLAY(50,_final, align='l')
        #p(_final)
        #os.system('taskkill /f /im exampleProcess.exe')
        _final = alphabetic_paint(all_process)

        r = RICH_TABLE_CREATOR(_final, len(all_process)//3,
                               box_picker=box.ROUNDED,
                               column_align='left',
                               num_side='left')
        k = r.assign_values()
        r._display(k)

        x = prompt('>>> ')
        try:
            y = int(x)
            #console.print(standard_distance, end='')
            _selected_process = _final[int(x)]
            _process_name = _selected_process.split(']')[-1]
            os.system(f'taskkill /f /im "{_process_name}"')
            p(f'{standard_distance}Killed {_selected_process}')
        except :
            break







def classifier():
    '''Classifies the files according to their file types and stores them in separate directory'''
    p('')
    _pat = all_file_paths['Downloads Folder']

    precomputed_formats = {}

    for k, v in all_file_formats.items():
        for _values in v:
            precomputed_formats[_values] = f'{_pat}/{k}'


    _all_files = os.listdir(_pat)
    _suc = 0
    _fail = 0
    for i in _all_files:
        try:

            _string = i.split('.')[-1]

            _source = f'{_pat}/{i}'
            if os.path.isdir(_source):
                p(f'{standard_distance}[green1 b i]{i} is a directory. Skipping ...')
                continue
            _destination = f'{precomputed_formats[_string]}/{i}'
            p(f'{standard_distance}[bright_yellow i b]Moving '
              f'[green b]{shortener(_source, 40)} [yellow]{shortener(_destination, 40)}')
            shutil.move(_source, _destination)
            _suc += 1


        except Exception as e:
            p(f'{standard_distance}[bright_red b i]{e} occurred - Possibly not in dictionary [bright_cyan] Skipping ...')
            _fail += 1

    p(f'\n{standard_distance}[bright_green i blink]Moved {_suc}[/] [bright_red i b u]Failed {_fail}')







'''Project Specific'''
def _timestamp_converter(k):
    m_ti = time.ctime(k)
    # Using the timestamp string to create a
    # time object/structure
    t_obj = time.strptime(m_ti)
    # Transforming the time object to a timestamp
    # of ISO 8601 format
    T_stamp = time.strftime("%Y-%m-%d %H:%M:%S", t_obj)
    return T_stamp

def get_modified_time(_path_to_file):
    k = os.path.getmtime(_path_to_file)
    _t = _timestamp_converter(k)
    return _t

def get_created_time(_path_to_file):
    k = os.path.getctime(_path_to_file)
    _t = _timestamp_converter(k)
    return _t


'''Displays the download data of a specific given date DAY - MONTH - YEAR '''
def download_data_monitor():
    p('')
    _store = [
        ['Downloads', all_file_paths['Downloads Folder']],
        ['HDD', all_file_paths['HDD']]
    ]
    '''An extra line for escaping the input line'''
    _menu = MENU('',[i[0] for i in _store])
    _menu.display()
    idx = _menu.default
    '''got the selected index'''
    #_default_dir = r'C:\Users\miraj\Downloads'
    _default_dir = _store[idx][1]
    _default_date = str(datetime.today()).split(' ')[0]
    _user = prompt(f'[bright_red on bright_white i b reverse]'
                   f' Year - Month - Day - {_default_date} >>> [/] ')
    _today = _user if _user not in ['',' '] else _default_date
    #_pp = r'C:\Users\miraj\Downloads'
    _store = FILE_MANAGER(_default_dir).file_info
    '''Already sorted by file size'''
    _total_size = 0
    _tab = Table(
        header_style='bright_yellow i b',
        box = None
    )
    _tab.add_column('PROPERTY NAME', style='bright_cyan i b', justify='right')
    _tab.add_column('SIZE (mb)', style='bright_white i b', justify='left')
    """Today date from date time library"""
    for idx,i in enumerate([j for j in _store]):
        #k = get_modified_time(f'{_store[int(x)][0]}')
        _mod = str(get_created_time(f'{i[0]}')).split(' ')[0]
        if _today in _mod:
            #p(f'{idx} {i}')
            _tab.add_row(shortener(extract_filename(i[0])), str(i[1]))
            _total_size += i[1] # add the size to display at the end row
    _tab.add_row('[green1 i b]TOTAL SIZE',f'[green1 i b]{_total_size:.3f}')
    p(Align(_tab, align='center'))
    '''
    T = RICH_TABLE_CREATOR(_tab, len(_tab), num_side='left', box_picker=box.ROUNDED)
    _view = T.assign_values()
    p(_view)
    #T._display(_view)
    '''


def video_cleanup():
    """Cleans the already captured video title from the video logs if it is not available anymore or deleted"""

    _ext = [extract_filename(i[0]) for i in project_movie] # new addition
    _ext.sort()


    # project movie
    a = readfile(all_file_paths['Video Window Capture'] if not nsfw[0] else all_file_paths["Explicit Videos"])
    '''a ^ is small file, nothing to worry about'''
    _not_found = []
    _found = []

    _dick = OrderedDict() # the clean pad
    #p(project_movie)
    idx = 0

    '''
    possible optimization
    sort & bisect
    '''

    from algo import binary_search_v2
    for k,v in a.items():
        _flag = False
        #for _p in project_movie:
        for _e in _ext:
            # v =name
            _seperated = None
            if ' - PotPlayer' in v: _seperated = v[:v.index(' - PotPlayer')]
            elif 'PotPlayer' in v: _seperated = v[:v.index('PotPlayer')]
            #if _seperated in _p[0]: # the slow method
            if type(binary_search_v2(_ext,_seperated)) == int:
                '''That means found the index only not list that returns in case of not found'''
                _flag = True
                break
        if _flag == False:
            p(f'{standard_distance}[bright_red i b]Not Found [magenta b i]{v}')
            _not_found.append(v)
            '''Have to append with the potplayer suffix to remove it from memory'''
        else:
            p(f'{standard_distance}[green1 i b]Found [bright_yellow b i]{v}')
            _found.append(v)
            """ Added string function to the index """
            _dick[str(idx)] = v
            idx += 1


    #p(_dick)
    p('')
    x = prompt('[green1 b i]Do you want to do this operation ??? ( Y / y ) >>> ')
    if x in ['Y','y']:
        write_json(all_file_paths['Video Window Capture'], _dick)
        p(f'{standard_distance}[bright_cyan b i]Deleted {len(_not_found)} undiscovered items,'
          f' kept {len(_found)} existed items, total {len(a)}')
    else:
        p(f'{standard_distance}[bold i green1]Items are intact and list is untouched')



def log_browser():
    video_log_dir = all_file_paths["Logs"]
    r = readfile(video_log_dir)
    for k,v in r.items():
        p(f'[i b]{standard_distance}{k}\t{v}')

"""Usually for a large file, specially games"""
def move_n_link():
    # robocopy r"E:\FIFA 23" "C:\Users\miraj\Downloads\FIFA 23" /sec /move /e
    # mklink r"E:\FIFA 23" "C:\Users\miraj\Downloads\FIFA 23" /j
    project_printer('TRANSFER BIG FILES AND LINK')
    _src = prompt('Enter the source >>> ', LGREEN)
    _dst = prompt('Enter the destination >>> ', LCYAN)
    os.system(f'"{_src}" "{_dst}"')


""" Not currently in use """
def rulebook():
    r = readfile(all_file_paths["Settings"])
    if r["rules"]["flag"]:
        """ The flag is true then load all the rules """
        store = [[k,v] for k,v in r["rules"]["book"].items()]
        """ Random choice """
        _found = random.choice(store)
        """ Make a panel """
        console.print(
            Align(
                Panel(
                    f'[{only_bright_colors()} i b]{_found[1]}',
                    title=f'[{only_bright_colors()} i b u o]{_found[0]}'
                ), align='center'
            )
        )

    else:
        console.print(
            Align(
                Panel(
                    "Permission Denied"
                ), align='center'
            )
        )

def journal() -> None:
    """ A journal method that is built to log every thing in day to day life """

    """
    To compile the journal extract the dates and compile the dates
    """
    os.system('cls')
    _file = readfile(all_file_paths["Journal"])
    _total_logs = len(_file)

    p('\n\n')
    recenter_v2(f'Total entries -> {_total_logs}', '[bright_yellow i b u]')
    p('')  # an empty line just for the aesthetic
    while True:
        _inp = prompt(f"[{random_color()} i b]What's on your mind ? / Compile "
                      f">>> ")

        if _inp.lower() == 'q': break
        elif _inp.lower() == '': pass
        elif _inp.lower().startswith('search '):
            """
            get the search string
            search in every day logs for that line 
            """
            _search_string0 = _inp.split(' ')[1:]
            _search_string = ' '.join(_search_string0)
            p('')
            _tot = 0
            for k,v in _file.items():
                if _search_string in v:
                    p(f'{standard_distance}{k} {underliner(v, [_search_string])}')
                    _tot+=1
            p(f'{standard_distance}[bright_cyan i b]Total match found [blink2]{_tot}\n')

        elif _inp.lower() == 'compile':
            _whole_day = []
            """ The compilation happens here """
            """
            input the year-month-date
            gather all the data
            then see if the date matches the keys
            if so then add to the master string
            """
            _date = prompt("Enter journal date YY-MM-DD "
                           f"{str(datetime.today()).split(" ")[0]}"
                           f">>> ", "bright_cyan i b").split(' ')[0]

            """ For time saving """
            if _date == 'today': _date = today_formattted()
            elif _date == 'yesterday':
                """ Find out today's date and look for the day before, that's it """
                _today = today_formattted()
                #store_ = defaultdict(list)
                _latest = None
                for k,v in _file.items():
                    if _today in k:
                        break
                    else:
                        time_ = k.split(' ')[0]
                        #store_[time_].append(v)
                        _latest = time_
                        """YY-MM-DD"""
                #p(store_[_latest])
                """ Just mark the date as yesterday and the rest is coded already """
                _date = _latest



            for k, v in _file.items():
                if _date in k and _date != "":
                    _whole_day.append(v)

            """ Get the window size and print new line """
            """ reduce at least 30 cols to be aesthetic """

            _whole_day = '. '.join(_whole_day)
            #_for_rich_string = ". ".join(_whole_day)
            _final_string = ''

            _screen_width = terminal_size() - 20


            """ Custom print not necessary otherwise """
            def custom_print():
                """Custom print by padding to the left and right"""
                _temp = _screen_width
                for w in _whole_day:

                    for letter in w:
                        console.print(f'{letter}', end='')
                        _temp -= 1
                        if _temp == 0:
                            _temp = _screen_width
                            console.print('\n', end=f"{standard_distance}")

            #custom_print()
            console.print(Align(Padding(underliner(_whole_day,
                                                 readfile(all_file_paths['Explicit Keywords']),
                                                   big_style='[bright_yellow]'),
                                        pad=(1,8)),
                                align='center'))


        else:
            """ Write to file """
            _file[str(datetime.now())] = _inp
            write_json(all_file_paths["Journal"], _file)



def game():
    """
    Continuously capture the window title
    Get the window title
    if the title matches any of the above then lock the title
    kill all the other threads
    start a loop
    time the start time

    rate the session
    update every 5 seconds
    end the time
    log the session
    start the threads again
    """

    _GAMES = [
        "RDR2.exe",#"Red Dead Redemption 2",
        'FIFA23.exe'
    ]

    """ have to build everything without any prompt to avoid program crash """
    """ Also keep the display as minimal as possible """
    _file = readfile(all_file_paths['Game'])

    func = str(current_function_name())
    THREAD_HASH[func] = [True, True, 5]

    _target_game = [None]
    """ The elapsed time """
    _time_gap = []
    _stats = []

    __terminal = [float('-inf'), float('-inf')] # lowest and highest temps
    pp = PRINTER()

    while True:
        try:
            if THREAD_HASH[func][0] == True:
                x = ""
                time.sleep(THREAD_HASH[func][2])
                _pr = get_running_process()
                _flag = False
                for i in _pr:
                    for g in _GAMES:
                        if g.lower() in i.lower():
                            x += g
                            _flag = True
                            break

                if _flag == True:
                    if _target_game[0] == None:
                        """ capture the window , for the first time """
                        _target_game[0] = x
                        p(f'\n{standard_distance}[bright_green i b]Now playing [bright_cyan]{x}')
                        """ Kill the threads """
                        #kill_threads(True, run_except = 'backup_creator')
                        #THREAD_HASH['backup_creator'][0] = False
                        THREAD_HASH['screensaver'][0] = False
                        """
                        Backup creator is the only method that causes the game to lag
                        Tested on - 2024 / 07 / 26 
                        """
                        _time_gap.append(time.time())
                    else:
                        """ _target_game[0] = [GAME] """
                        """
                        The main program
                        get the cpu gpu usage
                        """
                        #STRING_BUILDER(x.upper()).processor()
                        """
                        os.system('cls')
                        nl(8)
                        p(Align(Panel(x.upper()), align='center'))
                        """


                        """ the game is running and backend program is running as well """

                        __cpu_temp = get_cpu_temperature()
                        __cpu_usage = cpu_usage()
                        __gpu_temp = get_gpu_temperature()
                        __ram_usage = ram_usage().percent

                        if float(__cpu_temp) >= 88: beep() # play sound to confirm other than exiting the game

                        pp.call(f'CPU temp {float(__cpu_temp):.2f}','specific 2', end='\t')
                        pp.call(f'CPU usage {float(__cpu_usage):.2f}', 'specific 2', end='\t')
                        pp.call(f'GPU temp {float(__gpu_temp):.2f}', 'specific 2', end='\t')
                        pp.call(f'RAM usage {float(__ram_usage):.2f}', 'specific 2')

                        _stats.append([
                            #get_gpu_temperature(),
                            __cpu_usage,
                            __ram_usage,
                            __cpu_temp,
                            __gpu_temp

                            ]
                        )

                        """ determine the highest and the lowest """
                        __terminal[0] = max(__terminal[0], float(__cpu_temp)) # high cpu temp
                        __terminal[1] = max(__terminal[1], float(__gpu_temp)) # high gpu temp

                        _elapsed = f'{abs(_time_gap[-1] - time.time()):2f}'


                else:
                    if _target_game[0] == None:
                        pass
                    else:
                        """ The game finished playing """
                        p(f'{standard_distance}[bright_green i b]{_target_game[0]} ended !!!')

                        _time_gap.append(time.time())
                        _elapsed = abs(_time_gap[0] - _time_gap[1])
                        _el_formatted = time_formatter(_elapsed) # only for display
                        p(f'{standard_distance}[bright_yellow i b]Played for [blink]{_el_formatted[2]}')


                        pp.call(f'Highest CPU Temp -> {__terminal[0]:.2f}', 'specific 4',end = '\t')
                        pp.call(f'Highest GPU Temp -> {__terminal[1]:.2f}', 'specific 4')

                        """ Have to write to the file """
                        #p([_ans,_elapsed,_stats])

                        """ Write the game name """
                        if _target_game[0] not in _file.keys():
                            _file[_target_game[0]] = {}

                        """ Caused bug because of not reading the file , so silly xD"""
                        _dt = str(datetime.now())
                        _file[_target_game[0]][_dt] = [
                            _elapsed,
                            _stats
                        ]


                        """ Write to file """
                        write_json(all_file_paths["Game"], _file)

                        """ Clear the array """
                        _time_gap.clear()
                        _stats.clear()
                        _target_game[0] = None
                        __terminal = [float('-inf'), float('-inf')]


                        #_b = assistant(backup_creator)
                        _c = assistant(screensaver)
                        #_b.start()
                        _c.start()
                        #p(f'{standard_distance}[green1 b i blink]Backup Creator Started !!!')
                        p(f'{standard_distance}[green1 b i blink]Screensaver Started !!!')

            else:
                """ The termination flag """
                thread_terminator(func, func)
                break
        except Exception as e:
            p(f'{standard_distance}[bright_red i b]{e} occured !!!')


""" Just displays the game stats for now ( under development ) """
def game_stats():
    pr = PRINTER([])
    """ Making an instance """
    _file = readfile(all_file_paths["Game"])
    _dick = OrderedDict()

    """ Make the basic dictionary """
    for keys, values in _file.items():
        """ Keys are the names of the games """
        _dick[keys] = defaultdict(float)
        for sub_key, sub_value in values.items():
            """ Keys are the dates """
            _dates = sub_key.split(' ')[0]
            _dick[keys][_dates] += sub_value[0]

    for k,v in _dick.items():

        pr.call(k,'highlight')
        for k2,v2 in v.items():
            pr.call(k2, 'info', f'{standard_distance}{standard_distance}',end=' ')
            _time_calculation = v2/60
            _flag = False
            _time_string = ''
            if _time_calculation < 60:
                """ In minutes """
                _time_string += f'{_time_calculation} MINUTES'
            else:
                _time_string += f'{_time_calculation/60} HOURS'
            pr.call(_time_string, 'specific 0')

def capture_keylogs(array_length = 10):
    """ Keylog capturing method, the successor of KEYLOGGER class"""
    func = current_function_name()
    THREAD_HASH[func] = [True, True, 0, deque([[None, datetime.now()]], maxlen = array_length), 0]

    while True:
        if THREAD_HASH[func][0] is False:
            THREAD_HASH[func][1] = False
            THREAD_HASH[func][3].clear()
            break
        else:
            _key = read_keyboard()
            THREAD_HASH[func][3].append([_key, datetime.now()])
    thread_terminator(func, func)


def screensaver():
    """ shows info about the computer when the system is idle """
    _timeout = readfile(all_file_paths["Settings"])["screensaver"]
    """ FPS """
    func = current_function_name()
    THREAD_HASH[func] = [True, True, 3, deque([],maxlen=10), 0]

    _logs = [False]

    _idx = 0
    pp = PRINTER()

    while True:
        if THREAD_HASH[func][0] is True:
            time.sleep(THREAD_HASH[func][2])
            try:
                _time_difference = time_difference(THREAD_HASH['capture_keylogs'][3][-1][1],
                                               datetime.now())
            except IndexError as _ind:
                thread_terminator(func, func)
                break

            if _time_difference > _timeout:

                """ Show greetings if screen saver is initiated """
                if _logs[0] is False:
                    _logs[0] = True
                    nl(2)
                    pp.call(f'Keylog inactivity detected -> TIMECODE {datetime.now()} '
                            f'TIMEOUT -> {_timeout} Seconds','specific 6')
                    nl()

                _all_keys = [i for i in global_database.keys()]
                _length = len(_all_keys)
                if _length != 0:
                    if _idx >= _length:
                        _idx = 0

                    """ The original string that is displayed """
                    pp.call(f"{global_database[_all_keys[_idx]][0]}", 'specific')
                    pp.call("")

                    _idx += 1
                else:
                    p(_all_keys)
            else:
                if _logs[0] is True:
                    _logs[0] = False
                    nl()
                    pp.call(f'Resuming Session -> TIMECODE {datetime.now()}', 'specific 5')
                    nl()



        else:
            thread_terminator(func, func)
            break


""" Upgradable """
def data_compiler() -> None:
    """ append the values to global database """
    func = current_function_name()
    THREAD_HASH[func] = [True, True, 5, deque([], maxlen=10), 0]
    _funs = []

    """ All methods will submit their strings to thsi data manager """
    def _data_manager(func, _val):
        global_database[func].clear()
        global_database[func].append(_val)


    """ Method #1 Game Time"""
    def _today_game_time() -> None:
        """ method #1 """
        _r = readfile(all_file_paths["Game"])
        """ the game file """
        _temp = []
        _total_time = 0
        __game_time = 0 # total game time
        dick = {}
        for _key, _value in _r.items():
            """ _key is the game name """
            _time = 0
            for _date, _data in _value.items():
                """ the date matches the date today """
                if today_formattted() in _date:
                    """ today """
                    _time += _data[0]
                else:
                    """ any date other than today """
                    __game_time += _data[0]
                __only_date = _date.split(' ')[0]
                """ Add to dictionary """
                if __only_date not in dick:
                    dick[__only_date] = defaultdict(float)
                dick[__only_date][_key] += _data[0]


            """ Add individual game time to total time """
            _total_time += _time

            """ key is the game name and time should be formatted """
            _time_format = time_formatter(_time)
            _temp.append(f'{_key} {_time_format[0]:.2f} {_time_format[1]}')


        _total_time = time_formatter(_total_time)
        """ Add that to the end of the string """
        _temp.append(f'Total {_total_time[0]:.2f} {_total_time[1]}')


        """ Find the highest time amond days """
        __highest = [None, float('-inf')]
        __highest_dick = None
        for _days, _game_name in dick.items():
            _gtotal = sum([i for i in _game_name.values()])
            if _gtotal >= __highest[1]:
                __highest[1] = _gtotal
                __highest[0] = _days
                __highest_dick = _game_name


        __kk = [i for i in __highest_dick.keys()]
        _temp.append(f'\n{standard_distance}LONGEST GAMETIME -> '
                     f'{__kk[0]} {time_formatter(__highest_dick[__kk[0]])[2]} '
                     f'{__kk[1]} {time_formatter(__highest_dick[__kk[1]])[2]} ')

        _temp.append(f'{__highest[0]} '
                     f'{time_formatter(__highest[1])[2]}')


        _temp.append(f'\n{standard_distance}TOTAL GAMING HOURS -> {time_formatter(__game_time)[2]}')
        _func = current_function_name()
        _data_manager(_func, " ".join(_temp))

    """ Method #2 Show last watched movies """
    def _video_stats():
        _seasons = tv_series_seasons_episodes()
        __video_file = readfile(all_file_paths['Video Window Capture'] if not nsfw[0] else all_file_paths["Explicit Videos"])
        __keys = [i for i in __video_file.values()]
        __string = f'Last watched video is {video_name_formatter(__keys[-1])}'

        __grp = group_creator([i for i in __video_file.values()], num_toggle = True)
        __grp_dick = defaultdict(list)
        """ Make keys to values and vice versa """
        for k0,v0 in __grp.items():
            __grp_dick[v0].append(k0)

        """ Append to the main string """
        _total_running_tv_series = 0
        for k,v in __grp_dick.items():
            for _s in _seasons:
                if _s in v[0]:
                    _total_running_tv_series += 1
                    __string += (f'\n{standard_distance}'
                                 f'{_total_running_tv_series}\t'
                                 f'{video_name_formatter(underliner(v[-1], _seasons, big_style="[b]", small_style="[u]"))}')
                    break

        __string += f'\n{standard_distance}Total running TV Series count {_total_running_tv_series}'

        _data_manager(current_function_name(), __string)

    """ Method #3 Show Local Disk C stats """
    def __disk_stats():
        __stats = check_disk_usage('C:')
        __string = f'Available space on Local Disk C -> {__stats[2]} Gigabytes'
        """ Give a warning about low memory """
        if float(__stats[2]) < 30:
            __string += " *** WARNING ***"
        _data_manager(current_function_name(), __string)

    """ Method #4 Show the running threads and activity """
    def __threads_viewer():
        __temp = []
        for k,v in THREAD_HASH.items():
            """ Add the threads except the array values """
            __temp.append(f'{green_circle} {k}') if v[1] is True and v[0] is True \
                else __temp.append(f'{red_circle} {k}')
        __string = f'\n{standard_distance}'.join(__temp)
        _data_manager(current_function_name(), __string)



    def __downloads_folder_info():
        __video_dir = FILE_MANAGER(all_file_paths['Videos Folder']).only_video()
        __not_keys = readfile(all_file_paths['Explicit Keywords'])
        """ dir - size - extension - name - root """
        __temp = []
        __group = group_creator([i[3] for i in __video_dir])
        for _video in __video_dir:
            __name = _video[3]
            __size = _video[1]
            __temp.append(f'[{__group[__name]}]'
                          f'{underliner(__name, __not_keys, "[b]", "[u]")}[/]')

        __string = f'\n{standard_distance}'.join(__temp)
        _data_manager(current_function_name(), __string)



    """ Try to show every possible info about your pc """
    while True:
        time.sleep(THREAD_HASH[func][2])
        if THREAD_HASH[func][0] is True:
            _today_game_time()
            _video_stats()
            __disk_stats()
            __threads_viewer()
            #__downloads_folder_info()
        else:
            thread_terminator(func, func)
            break





from algo import binary_search_v2


class STREAK:
    def __init__(self, start_time: str, dick: dict = None):
        if dick is None:
            self.dick = {
                60 * 60 * 0: "NEWBIE",  # 0 Hours
                60 * 60 * 1: "BEGINNER",  # 1 Hour
                60 * 60 * 5: "STRONG",  # 5 hours
                60 * 60 * 10: "RISING STAR",  # 10 Hours
                60 * 60 * 24 * 1: "CHALLENGER",  # 1 day
                60 * 60 * 24 * 2: "COMMANDO",  # 2 days
                60 * 60 * 24 * 3: "CONQUEROR",  # 3 days
                60 * 60 * 24 * 7: "INVINCIBLE",  # 7 days
                60 * 60 * 24 * 14: "UNDEFEATED",  # 14 days
                60 * 60 * 24 * 30: "HERO",  # 1 Month
            }
        else:
            self.dick = dick

        self.key_list = sorted([i for i in self.dick.keys()])
        self.length = len(self.key_list)
        self.start_time = start_time
        self.current_pos = [None]
        self._diff = [None]

    def _time_diff(self):
        """ time difference between two datetime strings """
        __diff = time_difference(datetime.now(), self.start_time)
        self._diff[0] = abs(__diff)
        return abs(__diff)

    def _determine(self):
        """ the bisect value """
        __bisect = binary_search_v2(self.key_list, self._time_diff())
        self.current_pos[0] = __bisect if type(__bisect) == int else __bisect[1]

    def get_title(self, idx):
        __key = self.key_list[idx]
        __title = self.dick[__key]
        return [__title, __key]
    def _display(self):
        """ returns the title and net title of the streak"""
        __title = self.get_title(self.current_pos[0])
        if self.current_pos[0] + 1 < self.length:
            __next_title = self.get_title(self.current_pos[0] + 1)
        else:
            __next_title = None
        return [__title, __next_title]


class JUDGE:
    def __init__(self, _input, _output, _ac, solve, out):
        self._input = _input
        self._output = _output
        self._ac = _ac
        self.out = out
        self.announce = []
        self.solve = solve

        sys.stdin = open(self._input, 'r')
        sys.stdout = open(self._output, 'w')
        self.correct = readfile(_ac)

    def run_solution(self):
        self.solve()
        # showData()
        """ avoid show data to display as a formatted file """

    def if_correct(self):

        self.announce.append('CONGRATS')
        self.announce.append(f'{len(self.out)} / {len(self.out)} CORRECT')

    def if_not_correct(self):
        idx = 0
        for i, j in zip(self.correct, self.out):
            if i != j:
                self.announce.append(f'{idx} / {len(self.out)} MATCHED')
                self.announce.append(f'Error in line {idx + 1}')
                self.announce.append(f'EXPECTED\t-> {i}')
                self.announce.append(f'GOT \t\t-> {j}')

                """ where it happened """
                """
                idx2 = 0
                __temp_string = []
                for each1, each2 in zip(str(i), str(j)):
                    if str(each1) != str(each2):
                        __temp_string.append(str(i))
                        __temp_string.append(str(j))
                        break
                    else:
                        idx2 += 1
                __temp_string.sort(key = len, reverse = True)
                print(__temp_string)
                _greater = __temp_string[0]
                self.announce.append(f'\t\t-> {_greater}')
                self.announce.append(f'\t\t   {" " * idx2}^')
                """
                break

            else:
                idx += 1

    def local_judge(self):
        if self.correct == self.out:
            self.if_correct()
        else:
            self.if_not_correct()


def sol_launcher(solve, out:list) -> None:
    j = JUDGE(all_file_paths["CP"][0], all_file_paths["CP"][1], all_file_paths["CP"][2], solve, out)
    j.run_solution()
    j.local_judge()
    print("\n".join(j.announce), end='')



class ENIGMA:
    """ Next - Gen encryption engine """
    def __init__(self):
        self.encryption_logs = []
        self.encryption_key_dir = all_file_paths["Key"]
        self.name_toggle = True

    def generate_encryption_key(self, key_path_:str) -> None:
        key = Fernet.generate_key()
        with open(key_path_, 'wb') as filekey: filekey.write(key)

    def _display_logs(self) -> None:
        self.encryption_logs.sort(key = lambda x : x[0], reverse = True)
        pp = PRINTER()
        for i in self.encryption_logs:
            pp.call(i,'info')

    def encrypt_files(self, files_:list):
        key_ = self.encryption_key_dir
        self.encryption_logs.clear() # clear the logs
        with open(key_, 'rb') as filekey: key = filekey.read() # read the encryption key
        fernet = Fernet(key)
        for filename_ in files_:
            __log_array = []
            try:
                __start_time = time.time()
                with open(filename_, 'rb') as file: original = file.read()
                encrypted = fernet.encrypt(original)
                with open(filename_, 'wb') as encrypted_file: encrypted_file.write(encrypted)
                __elapsed = time.time() - __start_time

                if self.name_toggle is True:
                    """ change the name """
                    previously_gathered_names = readfile(all_file_paths["Encrypted Names"])
                    __dir = relative_path_from_file_v2(filename_)
                    __name_of_file = extract_filename(filename_)
                    __random_string = random_string()
                    """ append name with dirsctory """
                    previously_gathered_names[__random_string] = [__name_of_file, filename_]
                    write_json(all_file_paths["Encrypted Names"], previously_gathered_names)
                    __new_name = __dir + '\\' + __random_string
                    os.rename(filename_, __new_name)

                __log_array.extend([
                    __elapsed,
                    __name_of_file,
                    __random_string,
                    __dir,
                    True
                ])
            except Exception as __ex:
                __log_array.extend([__ex,False])
            self.encryption_logs.append(__log_array)

    def decrypt_files(self, files_:list):
        key_ = self.encryption_key_dir
        self.encryption_logs.clear() # clear the logs
        with open(key_, 'rb') as filekey: key = filekey.read()
        fernet = Fernet(key)
        for idx,filename_ in enumerate(files_):
            __log_array = []
            try:
                if self.name_toggle is True:
                    """ change the name """
                    previously_gathered_names = readfile(all_file_paths["Encrypted Names"])
                    __extracted = extract_filename(filename_)
                    __text_name_file = previously_gathered_names[__extracted][0]
                    """ only the name not the dir """
                    __dir = relative_path_from_file_v2(filename_)
                    __string_new_name = __dir + '\\' + __text_name_file

                    """ rename the file """
                    os.rename(filename_, __string_new_name)

                    del previously_gathered_names[__extracted]

                    with open(all_file_paths["Encrypted Names"], 'w') as __f:
                        json.dump(previously_gathered_names, __f)

                    filename_ = __string_new_name # make the change to previous filename

                __start_time = time.time()
                with open(filename_, 'rb') as enc_file: encrypted = enc_file.read()
                decrypted = fernet.decrypt(encrypted)
                with open(filename_, 'wb') as dec_file: dec_file.write(decrypted)
                __elapsed = time.time() - __start_time

                __log_array.extend([
                    __elapsed, # total time
                    __extracted,
                    __text_name_file,
                    __dir,
                    True
                ])

            except Exception as __ex:
                """ append the error and flag """
                __log_array.extend([str(__ex), False])
            self.encryption_logs.append(__log_array)


def show_splash(image_path, splash_time=3000):
    # Create a root window
    splash_root = tk.Tk()
    splash_root.overrideredirect(True)  # Remove window decorations
    splash_root.attributes('-alpha', .5)
    # Load the image
    image = Image.open(image_path)
    photo = ImageTk.PhotoImage(image)

    # Create a label to display the image
    label = tk.Label(splash_root, image=photo)
    label.pack()

    # Get screen width and height
    screen_width = splash_root.winfo_screenwidth()
    screen_height = splash_root.winfo_screenheight()

    # Get image size
    img_width = image.width
    img_height = image.height

    # Calculate position to center the image
    x = (screen_width // 2) - (img_width // 2)
    y = (screen_height // 2) - (img_height // 2)

    # Set window position and size
    splash_root.geometry(f"{img_width}x{img_height}+{x}+{y}")

    # Auto close the splash after specified time (ms)
    splash_root.after(splash_time, splash_root.destroy)

    splash_root.mainloop()



def show_splash_with_fade(image_path, splash_time=3000, fade_duration=1000):
    splash_root = tkinter.Tk()
    splash_root.overrideredirect(True)
    splash_root.attributes('-alpha', 0.0)  # Start fully transparent

    image = Image.open(image_path)
    photo = ImageTk.PhotoImage(image)

    label = tkinter.Label(splash_root, image=photo, borderwidth=0, highlightthickness=0)
    label.pack()

    screen_width = splash_root.winfo_screenwidth()
    screen_height = splash_root.winfo_screenheight()
    img_width, img_height = image.width, image.height
    x = (screen_width // 2) - (img_width // 2)
    y = (screen_height // 2) - (img_height // 2)
    splash_root.geometry(f"{img_width}x{img_height}+{x}+{y}")

    # Fade-in variables
    steps = 20
    interval = int(fade_duration / steps)
    alpha_increment = 1.0 / steps

    def fade_in(current_alpha=0.0):
        if current_alpha < 1.0:
            splash_root.attributes('-alpha', current_alpha)
            splash_root.after(interval, fade_in, current_alpha + alpha_increment)
        else:
            splash_root.attributes('-alpha', 1.0)

    fade_in()  # Start fade-in

    # Close after splash_time
    splash_root.after(splash_time, splash_root.destroy)
    splash_root.mainloop()



# all chrs have ascii values that's where this class comes in
class CRYPT:
    from string import ascii_lowercase, ascii_uppercase
    def __init__(self, data_ : any, iter_ = 1, crypt_ = True, garbageLength = 3) -> None:
        '''
        Encryption Level <=6 -> Good
        Encryption Level 7 -> High
        Encryption Level 8 -> Extreme
        '''
        self.data_ = str(data_) # convert everything to string
        # uppercase and lowercase letters
        self.allChars = [i for i in ascii_uppercase] + [j for j in ascii_lowercase]
        self.garbageLength = garbageLength
        self.iter_ = iter_
        self.extra__ = [',','.','?','/','{','}',')','(','!','@','#','$','%','^','&','*','-','+','=','_','[',']',';',':']
        self.concat = '' # this will be returned


        if crypt_ == True: self.forward() # encrypt
        else: self.rev() # decrypt
    
    # adds prefix zeroes
    @lru_cache
    def lengthFixer(self, string_ : str) -> str:
        return str(string_).zfill(self.garbageLength)

    @lru_cache
    def asciiVal(self, character_ = any) -> str:
        return ord(character_)

    @lru_cache
    def charVal(self, character_ = any) -> chr:
        try: return chr(int(character_))
        except ValueError : return character_ # for ''

    def obfuscate(self) -> str:
        """
        All of these will get cut out
        so write whatever u want but everything should be letters

        the random namespaces are
            uppercase chars
            lowercase chars

        """
        chaos__ = lambda : random.choice([True, False])
        foo__ = '' # the garbage dump
        if chaos__() is True:
            # self.extra__
            extreme__ = []
            ''' Punctuaions '''
            if chaos__() is True: extreme__.append(random.choice(self.extra__))
            """ alphabets """
            if chaos__() is True: extreme__.append(random.choice(self.allChars))
            # shuffle the garbage be more random
            random.shuffle(extreme__)
            foo__ += ''.join(extreme__) # lastly join with the main string

        else:
            foo__ += random.randint(1,self.garbageLength) * " "
            # join with the main string

        return foo__


    def forward(self) -> None:
        for it_ in range(self.iter_):
            
            self.concat = ''

            for d_ in self.data_:
                # currently two layers
                turnIntoNum = self.asciiVal(d_) # turn string into num
                addZeroes = self.lengthFixer(turnIntoNum) # add zeroes before them
    
                self.concat += self.obfuscate()
                # will add extra something which will be removed eventually

                self.concat += addZeroes
            
            self.data_ = self.concat

    def rev(self) -> None:
        for it_ in range(self.iter_):
            self.concat = ''

            # always divisible by 3
            idx = 0
            length__ = len(self.data_)
            ''' remove the random alphabets '''
            temp__ = ''
            for da_ in self.data_:
                if da_.isnumeric(): # only the digits
                    temp__ += da_

            ''' assign it to the temp '''
            self.data_ = temp__
            
            while idx < length__:

                singleNum = self.data_[idx:idx+self.garbageLength]
                onlyNum = self.charVal(singleNum)

                self.concat += str(onlyNum)

                idx += self.garbageLength
            
            self.data_ = self.concat

"""
Downlods a file from the internet
"""
def download_file(url : str, dName : str) -> list[bool, any]:
    import requests
    try:

        #save_path = url.split('/')[-1]
        save_path = dName
        """to avoid url incisistencyy"""
        
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(save_path, 'wb') as file:
            file.writelines(response.iter_content(chunk_size=8192))
        
        return [True, url]

    except Exception as ex__: return [False, ex__]


def compareFiles(list__) -> bool:
    result = filecmp.cmp(list__[0], list__[1], shallow=False)
    if result == True: return True
    else: return False

# timecode formatter
def advancedBackup(filename__ : str, dynamicAllocation = [0,10], backupLogs__ = backupLogs) -> bool:
    """
    Multiple backups
    Every 1 minute
    by integers
    maximum backup size capabilities
    """
    # [ folder creation - folder size - file copy if not same - deletion ] flag
    flags__ = [False, 0, False, False]
    # only the extension name
    modes__ = [
        [10], # backup versions / number of copies
        [20] # MB limit
    ]
    '''
    mode 0 =>
        number of files will be created 10, whatever the size
    mode 1 =>
        the directory will constitite of fized aloocated size
    '''

    splitExtension = lambda file__ : "".join(file__.split('.')[:-1])
    relativePath = relative_path_from_file_v2(filename__) # relative path
    onlyFileName = extract_filename(filename__) # filename with extension
    extension__ = onlyFileName.split('.')[-1] # extension without the dot

    backupDir = 'Backup ' + ''.join(onlyFileName.split('.')[:-1])
    directoryExists = os.path.exists(relativePath + '\\' + backupDir)
    # create new directory if does not exist
    if directoryExists == False :
        #p(f'{standard_distance}[bright_green i b blink]Backup directory not found, Created for first time !')
        flags__[0] = True # check the folder flag to True
        os.system(F'mkdir "{relativePath}\\{backupDir}"')

    laterDir__ = F'{relativePath}\\{backupDir}' # path with the inside of Backup folder
    allFilesInsideThatDir = os.listdir(laterDir__)
    __onlyNames = [int(splitExtension(i)) for i in allFilesInsideThatDir]
    __onlyNames.sort()

    # deletes a range of files given the array
    def batchDelete(array_ : list) -> None:
        for __a in array_:
            __name = laterDir__ + '\\' + str(__a) + '.' + extension__
            send2trash(__name)

    if len(allFilesInsideThatDir) == 0:
        """
        If there are no files then it will simple create a file, won't bother about the size anyway
        """
        shutil.copy(filename__, laterDir__ + F'\\0.{extension__}')
        flags__[2] = True
    else:
        if dynamicAllocation[0] == 0:
            # number of backups
            # get the current size of the array
            __length = len(allFilesInsideThatDir)
            if __length >= dynamicAllocation[1]:
                # if the number of files exceed the number of allocated files
                exceeded__ = __length - dynamicAllocation[1]
                """
                1 2 3 4 5 6
                1 2 3
                """
                finalArray = __onlyNames[:exceeded__]
                batchDelete(finalArray)
                flags__[3] = True

        else:
            """
            <== ---------------------------- THIS VERSION IS DEPRECATED ------------------------- ==>
            For duynamic size management
            """
            dirSize__ = get_dir_size(laterDir__, 'mb')
            flags__[1] = dirSize__ # change the log dir size


            if dirSize__ >= dynamicAllocation:
                # delete the first
                min__ = min(__onlyNames)
                nam__ = laterDir__ + '\\' + str(min__) + '.' + extension__
                #send2trash(nam__)
                os.remove(nam__) # delete permanently
                #p(f'Deleted {nam__} to save space')
                flags__[3] = True


        # multiple files are present
        # find the largest file and add one to it
        oldName__ = max(__onlyNames)
        oldPath__ = laterDir__ + F'\\{oldName__}.{extension__}'
        newName__ = oldName__ + 1
        fullPathOfNewFile = laterDir__ + F'\\{newName__}.{extension__}'
        
        if compareFiles([oldPath__, filename__]) == False:
            shutil.copy(filename__, fullPathOfNewFile)
            #p(F'{standard_distance}[bright_yellow]Created {newName__}')
            flags__[2] = True # file creation flag
        else:
            #p(F'{standard_distance}[bright_yellow]Same file, skipping creation{newName__}'
            pass
    backupLogs__.append(flags__)



def tick(seconds__ : int, string__ = 'Sleeping ...') -> None:
    """
    Sleeps with 1 second at a time
    """
    p(F'{standard_distance}','')
    """print spaces before"""
    if string__ != None: p(f'[bright_cyan]{string__}',' ')
    for i in range(1,seconds__+1):
        p(f'[bright_green b blink]{i}',' ')
        time.sleep(1)
    
    """add garbage value"""
    p(''*100,'\r')