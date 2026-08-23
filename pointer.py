import os
import tkinter as tk
import pyperclip
import threading
import keyboard
import requests
import base64
from io import BytesIO
from PIL import ImageGrab
import pyautogui   
import time        
import random     
import mss
from PIL import Image
import uiautomation as auto  
import pythoncom

import ctypes
from ctypes import wintypes, POINTER, c_void_p, byref
import comtypes.client


comtypes.client.GetModule('oleacc.dll')

IID_IServiceProvider = comtypes.GUID("{6D5140C1-7436-11CE-8034-00AA006009FA}")
IID_IAccessible2 = comtypes.GUID("{E89F726E-C4F4-4C19-BB19-B647D7FA8478}")

oleacc = ctypes.windll.oleacc



VERCEL_API_URL = 'https://new-pointer.vercel.app/api'

# Session reusable connection ke liye
session = requests.Session()

class IQPointer:
    def __init__(self):

        self.hidden_master = tk.Tk()
        # 🚨 HACK 1: Naam ekdum khali chhod do!
        self.hidden_master.title("") 
        self.hidden_master.withdraw() 

        self.root = tk.Toplevel(self.hidden_master)
        # 🚨 HACK 2: Isko bhi ekdum khali (Blank) kar do
        self.root.title("")
        
        #self.root = tk.Tk()
        self.root.attributes('-topmost', True)
        self.root.overrideredirect(True)
        

        self.root.attributes('-transparentcolor', 'white')
        self.root.config(bg='white')

        # Stealth Label
        self.label = tk.Label(self.root, text=".", font=('Consolas', 8, 'bold'), 
                            fg='#d3d3d3', bg='white', wraplength=350, justify="left")
        self.label.pack()


        self.code_window = tk.Toplevel(self.root)
        self.code_window.attributes('-topmost', True)
        self.code_window.overrideredirect(True)
        
        
        self.code_window.attributes('-transparentcolor', 'white')
        
        
        self.code_window.attributes('-alpha', 0.75) 
        self.code_window.withdraw() 
        
        
        self.code_text = tk.Text(self.code_window, font=('Consolas', 8, 'bold'), bg='white', fg='#d3d3d3', 
                                 width=55, height=20, relief='flat', highlightthickness=0,
                                 insertbackground='white')
        self.code_text.pack()
        self.is_code_visible = False


        self.last_text = pyperclip.paste()
        self.is_hidden = False 
        self.is_processing = False #  Lock rakha hai 

        
        self.snip_step = 0
        self.snip_step_deep = 0  
        self.snip_step_ia2 = 0  
        self.snip_x1 = 0
        self.snip_y1 = 0

        
        self.is_typing = False
        self.is_paused = False
        self.text_to_type = ""
        self.type_index = 0

        
        self.mash_text = ""
        self.mash_index = 0
        self.mash_hook = None

        
        self.is_merge_mode = False
        self.merge_buffer = ""
        
        # --- HOTKEYS ---
        keyboard.add_hotkey('1+c', self.trigger_api)
        keyboard.add_hotkey('caps lock', self.stealth_hide) 
        keyboard.add_hotkey('1+`', self.stealth_show)
        keyboard.add_hotkey('9+q', self.panic_exit)  # ctrl + q
        keyboard.add_hotkey('1+v', self.auto_hide)
        keyboard.add_hotkey('1+s', self.screen_read_trigger) # Scan 1 + s
        keyboard.add_hotkey('1+r', self.retry_api)              
        keyboard.add_hotkey('a+v', self.force_paste)          
        keyboard.add_hotkey('a+x', self.toggle_code_view)    
        #  NAYA: Stealth Scroll ke hotkeys
        keyboard.add_hotkey('a+up', self.scroll_up)          
        keyboard.add_hotkey('a+down', self.scroll_down)      
        keyboard.add_hotkey('f10', self.extract_text_by_area) # f10
        keyboard.add_hotkey('1+w', self.extract_text_by_area_deep) #f9

        keyboard.add_hotkey('1+q', self.extract_text_by_area_ia2) # f8
        keyboard.add_hotkey('a+c', self.toggle_merge_mode)


        # "Alt + M" 
        keyboard.add_hotkey('a+m', self.start_mash_mode)


        
        self.current_mode = "dsa"  # Default 
        
        keyboard.add_hotkey('a+1', lambda: self.change_mode("aptitude"))
        keyboard.add_hotkey('a+2', lambda: self.change_mode("dsa"))
        keyboard.add_hotkey('a+3', lambda: self.change_mode("fullstack"))
        keyboard.add_hotkey('a+4', lambda: self.change_mode("aws"))
        keyboard.add_hotkey('a+5', lambda: self.change_mode("ocr")) 
        
        self.update_ui()
        self.monitor_loop()
        self.root.mainloop()


       
    def change_mode(self, mode):
        self.current_mode = mode
        if mode == "aptitude":
            self.label.config(fg="#d3d3d3", text="ap")  
        elif mode == "dsa":
            self.label.config(fg="#d3d3d3", text="dsa")  
        elif mode == "fullstack":
            self.label.config(fg="#d3d3d3", text="fu")  
        elif mode == "aws":
            self.label.config(fg="#d3d3d3", text="aw")  
        elif mode == "ocr":
            self.label.config(fg="#d3d3d3", text="cp")  

        # 1 second baad wapas stealth dot (.) ban jayega
        self.root.after(1000, lambda: self.label.config(text="."))

    def retry_api(self):
        """Manually trigger last copied text again"""
        
        if self.is_typing or getattr(self, 'mash_hook', None):
            return

        current_text = pyperclip.paste()
        if len(current_text.strip()) > 5:
            self.label.config(text="re..")
            
            threading.Thread(target=self.get_ai_answer, args=(current_text,), daemon=True).start()

    
    def extract_text_by_area(self):
        if self.is_hidden or self.is_processing:
            return

        if self.snip_step == 0:
            
            self.snip_x1, self.snip_y1 = pyautogui.position()
            self.snip_step = 1
            self.label.config(text="..") 
        else:
            
            x2, y2 = pyautogui.position()
            self.snip_step = 0
            self.label.config(text="..")
            
            
            left = min(self.snip_x1, x2)
            right = max(self.snip_x1, x2)
            top = min(self.snip_y1, y2)
            bottom = max(self.snip_y1, y2)
            
            
            threading.Thread(target=self.process_area_extraction, args=(left, right, top, bottom), daemon=True).start()

    
    def process_area_extraction(self, left, right, top, bottom):
        try:
            pythoncom.CoInitialize()
            self.is_processing = True
            
            
            main_app = auto.ControlFromPoint(int(left), int(top)).GetTopLevelControl()
            
            full_text = ""
            
            
            for item, depth in auto.WalkControl(main_app, maxDepth=8):
                try:
                    rect = item.BoundingRectangle
                    
                    cx = (rect.left + rect.right) / 2
                    cy = (rect.top + rect.bottom) / 2
                    
                    
                    if left <= cx <= right and top <= cy <= bottom:
                        text = ""
                        
                        
                        try:
                            
                            if item.ControlType == auto.ControlType.EditControl:
                                text = item.GetValuePattern().Value
                        except: 
                            pass
                            
                        
                        if not text:
                            text = item.Name

                       
                        if text and text.strip() and len(text.strip()) > 1 and text.strip() not in full_text:
                            full_text += text.strip() + "\n"
                except:
                    pass
            
            if full_text and len(full_text.strip()) > 3:
                clean_text = full_text.strip()[:3500] 
                
                
                pyperclip.copy(clean_text)
                self.last_text = clean_text 
                

                
                self.label.config(text="c-ok") 
                self.root.after(1000, lambda: self.label.config(text=".")) 
            else:
                self.label.config(text="no-txt")
                self.root.after(1000, lambda: self.label.config(text=".")) 

        except Exception as e:
            self.label.config(text="ex-err")
        finally:
            self.is_processing = False
            pythoncom.CoUninitialize()

    #f9
    def extract_text_by_area_deep(self):
        if self.is_hidden or self.is_processing:
            return

        if self.snip_step_deep == 0:
            
            self.snip_x1, self.snip_y1 = pyautogui.position()
            self.snip_step_deep = 1
            self.label.config(text="..") 
        else:
            
            x2, y2 = pyautogui.position()
            self.snip_step_deep = 0
            self.label.config(text="..") 
            
            left = min(self.snip_x1, x2)
            right = max(self.snip_x1, x2)
            top = min(self.snip_y1, y2)
            bottom = max(self.snip_y1, y2)
            
            
            threading.Thread(target=self.process_deep_area_extraction, args=(left, right, top, bottom), daemon=True).start()

    def process_deep_area_extraction(self, left, right, top, bottom):
        try:
            
            pythoncom.CoInitialize()
            self.is_processing = True
            full_text = ""
            
            # Chrome ke liye Root element sahi se pakdo
            main_window = auto.ControlFromPoint(int(left), int(top)).GetTopLevelControl()
            
            # 🔥 CHROME BYPASS: WalkControl depth badha di hai
            for item, depth in auto.WalkControl(main_window, maxDepth=14):
                try:
                    
                    rect = item.BoundingRectangle
                    if not rect: continue
                        
                    cx = (rect.left + rect.right) / 2
                    cy = (rect.top + rect.bottom) / 2
                    
                    # 🎯 BOX LOGIC: Thoda buffer rakha hai taki edges miss na ho
                    if (left - 10) <= cx <= (right + 10) and (top - 10) <= cy <= (bottom + 10):
                        text = ""
                        
                        # 1. Sabse pehle Chrome ka TextPattern try karein (Sabse accurate)
                        try:
                            text = item.GetTextPattern().DocumentRange.GetText(-1)
                        except:
                            pass
                        
                        # 2. Agar TextPattern fail ho, toh Name property
                        if not text:
                            try: text = item.Name
                            except: pass
                            
                        # 3. Agar fir bhi na mile, toh LegacyValuePattern (Radio buttons ke liye)
                        if not text:
                            try:
                                text = item.GetLegacyIAccessiblePattern().Value
                            except: pass

                        # Append logic
                        if text and text.strip() and len(text.strip()) > 1:
                            clean_text = text.strip()
                            if clean_text not in full_text:
                                full_text += clean_text + "\n"
                                
                except Exception as inner_e:
                    pass 
            
            if full_text and len(full_text.strip()) > 3:
                clean_text = full_text.strip()[:3500] 
                
                # 🧠 SMART MERGE LOGIC
                if self.is_merge_mode:
                    if not self.merge_buffer:
                        # Pehli baar dabaya -> Question save karo (API ko mat bhejo)
                        self.merge_buffer = clean_text + "\n"
                        self.root.after(0, lambda: self.label.config(text="1/2"))
                        self.root.after(1000, lambda: self.label.config(text="."))
                    else:
                        # Dusri baar dabaya -> Code jod do aur API ko bhej do!
                        final_text = self.merge_buffer + clean_text
                        pyperclip.copy(final_text)
                        self.last_text = final_text
                        
                        # Kaam hone ke baad Merge Mode auto-off kar do taaki agla question normal chale
                        self.is_merge_mode = False 
                        self.merge_buffer = ""
                        
                        self.root.after(0, lambda: self.label.config(text="2/2"))
                        self.root.after(1000, lambda: self.label.config(text="."))
                else:
                    # NORMAL MODE (Agar Alt+C nahi dabaya hai toh jaise pehle chalta tha waise chalega)
                    pyperclip.copy(clean_text)
                    self.last_text = clean_text 
                    self.root.after(0, lambda: self.label.config(text="cp")) 
                    self.root.after(1000, lambda: self.label.config(text="."))  
            else:
                self.root.after(0, lambda: self.label.config(text="n-txt"))
                self.root.after(1000, lambda: self.label.config(text=".")) 

        except Exception as e:
            self.root.after(0, lambda: self.label.config(text="ex-err"))
            self.root.after(1000, lambda: self.label.config(text=".")) 
        finally:
            self.is_processing = False
            pythoncom.CoUninitialize() 
    # =======================================================


    # =======================================================
    #f8
    # =======================================================
    def extract_text_by_area_ia2(self):
        if self.is_hidden or self.is_processing:
            return

        if self.snip_step_ia2 == 0:
            
            self.snip_x1, self.snip_y1 = pyautogui.position()
            self.snip_step_ia2 = 1
            self.label.config(text="..") 
        else:
            
            x2, y2 = pyautogui.position()
            self.snip_step_ia2 = 0
            self.label.config(text="..") 
            
            left = min(self.snip_x1, x2)
            right = max(self.snip_x1, x2)
            top = min(self.snip_y1, y2)
            bottom = max(self.snip_y1, y2)
            
            
            threading.Thread(target=self.process_ia2_area_extraction, args=(left, right, top, bottom), daemon=True).start()



    def process_ia2_area_extraction(self, left, right, top, bottom):
        try:
            pythoncom.CoInitialize()
            self.is_processing = True
            full_text = ""
            
            
            main_window = auto.ControlFromPoint(int(left), int(top)).GetTopLevelControl()
            
            
            blacklist_words = ["file://", ".html"]
            
            
            for item, depth in auto.WalkControl(main_window, maxDepth=14):
                try:
                    rect = item.BoundingRectangle
                    if not rect:
                        continue
                        
                    cx = (rect.left + rect.right) / 2
                    cy = (rect.top + rect.bottom) / 2
                    
                   
                    if left <= cx <= right and top <= cy <= bottom:
                        text = ""
                        
                       
                        try:
                            legacy = item.GetLegacyIAccessiblePattern()
                            if legacy:
                                text = legacy.Value
                                if not text:
                                    text = legacy.Name
                        except:
                            pass
                            
                      
                        if not text:
                            try:
                                if item.ControlType in [auto.ControlType.EditControl, auto.ControlType.TextControl, auto.ControlType.DocumentControl]:
                                    text = item.GetValuePattern().Value
                            except: pass
                            
                        if not text:
                            try: text = item.Name
                            except: pass
                            
                       
                        if text and text.strip() and len(text.strip()) > 1:
                            clean_text_line = text.strip()
                            
                            # Blacklist check
                            if any(bad_word.lower() in clean_text_line.lower() for bad_word in blacklist_words):
                                continue 
                                
                            if clean_text_line not in full_text:
                                full_text += clean_text_line + "\n"
                            
                except Exception as inner_e:
                    pass 
            
            if full_text and len(full_text.strip()) > 3:
                clean_text = full_text.strip()[:3500] 
                
               
                if self.is_merge_mode:
                    if not self.merge_buffer:
                        
                        self.merge_buffer = clean_text + "\n"
                        self.root.after(0, lambda: self.label.config(text="1/2"))
                        self.root.after(1000, lambda: self.label.config(text="."))
                    else:
                        
                        final_text = self.merge_buffer + clean_text
                        pyperclip.copy(final_text)
                        self.last_text = final_text
                        
                       
                        self.is_merge_mode = False 
                        self.merge_buffer = ""
                        
                        self.root.after(0, lambda: self.label.config(text="2/2"))
                        self.root.after(1000, lambda: self.label.config(text="."))
                else:
                    
                    pyperclip.copy(clean_text)
                    self.last_text = clean_text 
                    self.root.after(0, lambda: self.label.config(text="cp")) 
                    self.root.after(1000, lambda: self.label.config(text="."))  
            else:
                self.root.after(0, lambda: self.label.config(text="n-txt"))
                self.root.after(1000, lambda: self.label.config(text=".")) 

        except Exception as e:
            self.root.after(0, lambda: self.label.config(text="ex-err"))
            self.root.after(1000, lambda: self.label.config(text=".")) 
        finally:
            self.is_processing = False
            pythoncom.CoUninitialize()
    

    def screen_read_trigger(self):
        """Screenshot scan logic with Anti-Spam Lock"""
        if self.is_processing:
            return 
        try:
            self.is_processing = True 
            self.label.config(text="Sc")

            screenshot = None

            
            try:
                with mss.MSS() as sct:
                    monitor = sct.monitors[1]
                    sct_img = sct.grab(monitor)
                    screenshot = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
            except: pass

            
            if screenshot is None:
                screenshot = ImageGrab.grab()

            if screenshot:
                buffered = BytesIO()
                screenshot.save(buffered, format="JPEG", quality=50) 
                img_str = base64.b64encode(buffered.getvalue()).decode('utf-8')
                threading.Thread(target=self.get_ai_vision_answer, args=(img_str,), daemon=True).start()

            else:
                self.label.config(text="er-img")
                self.is_processing = False

        except Exception as e:
            self.label.config(text="sc-er")
            self.is_processing = False 

    def get_ai_vision_answer(self, img_data):
        try:
            response = session.post(VERCEL_API_URL, json={'image': img_data, 'mode': self.current_mode}, timeout=60)
            if response.status_code == 200:
                answer = response.json().get('answer', '')
                if answer:
                    
                    if "Please provide" in answer or "I cannot" in answer or "does not contain" in answer or "BLANK_DATA" in answer:
                        answer = "sc-er"

                    
                    pyperclip.copy(answer) 
                    self.last_text = answer 


                    
                    if len(answer) > 15:
                        self.root.after(0, lambda: self.label.config(text="P")) 
                        self.root.after(1000, lambda: self.label.config(text="."))
                    else:
                        self.root.after(0, lambda: self.label.config(text=answer)) 

                else:
                    self.root.after(0, lambda: self.label.config(text="EMPTY"))
            else:
                self.root.after(0, lambda: self.label.config(text="sr-er"))
        except:
            self.root.after(0, lambda: self.label.config(text="TIMEOUT"))
        finally:
            self.is_processing = False 

    def trigger_api(self):
        if self.is_hidden: return  
        self.root.after(500, self.process_request)

    def monitor_loop(self):
        self.process_request()
        self.root.after(300, self.monitor_loop)

    def process_request(self):
        if self.is_processing:
            return

        try:
            current_text = pyperclip.paste()
            if current_text != self.last_text and len(current_text.strip()) > 5:
                
                if "DONE" in current_text or "chars)" in current_text: 
                    return
                
                self.last_text = current_text
                if not self.is_hidden:
                    self.label.config(text="..")
                    self.is_processing = True
                    threading.Thread(target=self.get_ai_answer, args=(current_text,), daemon=True).start()
        except: pass

    def get_ai_answer(self, text):
        try:
            response = session.post(VERCEL_API_URL, json={'text': text, 'mode': self.current_mode}, timeout=60)
            if response.status_code == 200:
                answer = response.json().get('answer', '')
                if answer:
                    
                    if "Please provide the text" in answer or answer == "BLANK_DATA":
                        answer = "C-ERR"

                    
                    pyperclip.copy(answer)
                    self.last_text = answer


                   
                    if len(answer) > 15:
                        self.root.after(0, lambda: self.label.config(text="DONE"))
                        self.root.after(1000, lambda: self.label.config(text=".")) 
                    else:
                        self.root.after(0, lambda: self.label.config(text=answer)) 


            else:
                self.root.after(0, lambda: self.label.config(text=f"sr-er"))

        except:
            self.root.after(0, lambda: self.label.config(text="TIMEOUT"))

        finally:
            
            self.is_processing = False
 

    def stealth_hide(self):
        self.is_hidden = True
        self.is_paused = True   
        self.root.withdraw()
        self.code_window.withdraw()  
        self.is_code_visible = False
        
        if getattr(self, 'mash_hook', None):
            keyboard.unhook(self.mash_hook)
            self.mash_hook = None

    def stealth_show(self):
        self.is_hidden = False
        self.root.deiconify()

    def panic_exit(self):
        os._exit(0)

    def auto_hide(self):
        self.label.config(text=".")

    def toggle_merge_mode(self):
        """Alt + C dabane par Merge Mode ON/OFF karega"""
        if self.is_hidden: return
        
        self.is_merge_mode = not self.is_merge_mode
        self.merge_buffer = "" 
        
        if self.is_merge_mode:
            self.label.config(text="c-on")  
        else:
            self.label.config(text="c-off") 
            
        self.root.after(1000, lambda: self.label.config(text="."))

  
    def force_paste(self):
        if self.is_hidden: 
            return 
        
        try:
            raw_clipboard = pyperclip.paste()
            
            current_clipboard = raw_clipboard.replace('\xa0', ' ').replace('\r\n', '\n').replace('*', '')
            
            if self.is_typing and self.text_to_type != current_clipboard:
                self.is_typing = False 
                time.sleep(0.1)        
                
            if self.is_typing:
                if self.is_paused:
                    self.is_paused = False  
                    self.label.config(text="t..")
                    self.root.after(1000, lambda: self.label.config(text=".."))
                else:
                    self.is_paused = True   
                    self.label.config(text="psd")
                    self.root.after(1000, lambda: self.label.config(text="."))
            else:
                self.text_to_type = current_clipboard
                if self.text_to_type:
                    self.label.config(text="t..")
                    self.root.after(1000, lambda: self.label.config(text=".."))
                    self.type_index = 0
                    self.is_typing = True
                    self.is_paused = False
                    threading.Thread(target=self.type_worker, daemon=True).start()
        except:
            pass

    def type_worker(self):
        try:
            time.sleep(0.5) 
            
            
            keyboard.release('alt')
            pyautogui.keyUp('alt')
            
            is_start_of_line = True  
            was_paused = False  
            
            while self.type_index < len(self.text_to_type) and self.is_typing:
                if self.is_paused:
                    was_paused = True 
                    time.sleep(0.1) 
                    continue
                    
                if was_paused:
                    time.sleep(0.5) 
                    was_paused = False
                    
                    keyboard.release('alt')
                    pyautogui.keyUp('alt')

                char = self.text_to_type[self.type_index]
                
                
                if char == '\n':
                    is_start_of_line = True
                    pyautogui.press('enter') 
                    self.type_index += 1
                    continue
                    
                
                if is_start_of_line and char in [' ', '\t']:
                    self.type_index += 1
                    continue 
                    
                is_start_of_line = False
                
               
                pyautogui.write(char)
                self.type_index += 1
                
                
                time.sleep(random.uniform(0.04, 0.06)) 
                
            
            if self.is_typing: 
                self.is_typing = False
                if not self.is_hidden:
                    self.label.config(text="d")
                    self.root.after(1000, lambda: self.label.config(text="."))
                    
        except Exception as e:
            
            self.is_typing = False
            if not self.is_hidden:
                self.label.config(text="err")

    
    
    def start_mash_mode(self):
        if self.is_hidden: return
        try:
            
            current_clipboard = pyperclip.paste().replace('\xa0', ' ').replace('\r\n', '\n').replace('**', '')
            
            
            if getattr(self, 'mash_hook', None):
                keyboard.unhook(self.mash_hook)
                self.mash_hook = None
                self.label.config(text="m-off")
                self.root.after(1000, lambda: self.label.config(text=".")) 
                return

            
            if getattr(self, 'mash_text', '') != current_clipboard:
                self.mash_text = current_clipboard
                self.mash_index = 0
                self.is_start_of_line = True 

            if self.mash_text:
                self.label.config(text="m-on")
                self.root.after(1000, lambda: self.label.config(text=".")) 
                
                
                self.mash_hook = keyboard.on_press(self.mash_callback, suppress=True)
        except Exception as e: 
            pass

    
    def mash_callback(self, event):
        
        if event.event_type != keyboard.KEY_DOWN:
            return True 
            
        
        if len(event.name) > 1 or event.name == 'space':
            return True 

        if self.mash_index < len(self.mash_text):
            
            
            while getattr(self, 'is_start_of_line', False) and self.mash_index < len(self.mash_text) and self.mash_text[self.mash_index] in [' ', '\t']:
                self.mash_index += 1
                
            
            if self.mash_index >= len(self.mash_text):
                keyboard.unhook(self.mash_hook)
                self.mash_hook = None
                self.label.config(text="d-dn")
                self.root.after(1000, lambda: self.label.config(text="."))
                return False

            char = self.mash_text[self.mash_index]
                
            
            if char == '\n':
                keyboard.send('enter')
                self.is_start_of_line = True  
            else:
                keyboard.write(char)
                self.is_start_of_line = False 
                
            self.mash_index += 1
            
            
            if self.mash_index >= len(self.mash_text):
                keyboard.unhook(self.mash_hook)
                self.mash_hook = None
                self.label.config(text="m-dn")
                self.root.after(1000, lambda: self.label.config(text="."))

            return False 
            
        return True

                
    def update_ui(self):
        try:
            x, y = self.root.winfo_pointerxy()
            
            if not self.is_hidden:               
                self.root.geometry(f"+{x+22}+{y+22}")

                
            if self.is_code_visible:
                
                if abs(x - getattr(self, 'open_x', x)) > 50 or abs(y - getattr(self, 'open_y', y)) > 50:
                    self.code_window.withdraw()
                    self.is_code_visible = False

            self.root.after(30, self.update_ui)
        except: pass

        
    def toggle_code_view(self):
        if self.is_hidden: 
            return 
            
        if self.is_code_visible:
           
            self.code_window.withdraw()
            self.is_code_visible = False
        else:
            
            current_data = pyperclip.paste()
            self.code_text.delete('1.0', tk.END) # Purana clear karo
            self.code_text.insert(tk.END, current_data) # Naya daalo
            
            
            x, y = self.root.winfo_pointerxy()

            
            self.open_x = x
            self.open_y = y

            self.code_window.geometry(f"+{x+30}+{y+30}")
            self.code_window.deiconify() 
            self.is_code_visible = True

    
    def scroll_up(self):
        
        if self.is_code_visible:
            try:
                
                self.code_text.yview_scroll(-2, "units")
            except: pass

    def scroll_down(self):
        if self.is_code_visible:
            try:
                
                self.code_text.yview_scroll(2, "units")
            except: pass



if __name__ == "__main__":
    app = IQPointer()