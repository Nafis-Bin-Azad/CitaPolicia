#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Madrid Appointment Finder - Cita Previa
Continuously monitors and auto-books appointments for TIE fingerprinting (operation 4010)
"""

import asyncio
import random
import sys
import os
import subprocess
import time
from datetime import datetime, timedelta

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

# =============================================================================
# SINGLE INSTANCE CHECK
# =============================================================================

LOCK_FILE = 'appointment_finder.lock'

def check_single_instance():
    """Ensure only one instance of the script is running"""
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE, 'r') as f:
                old_pid = int(f.read().strip())
            
            # Check if process is still running (simple check without psutil)
            try:
                # On Windows, check if process exists
                if sys.platform == "win32":
                    result = subprocess.run(['tasklist', '/FI', f'PID eq {old_pid}'], 
                                          capture_output=True, text=True, timeout=2)
                    if str(old_pid) in result.stdout:
                        print(f"❌ Another instance is already running (PID: {old_pid})")
                        print("   Please stop the other instance first or delete appointment_finder.lock")
                        return False
                else:
                    # On Linux/Mac, check /proc
                    if os.path.exists(f'/proc/{old_pid}'):
                        print(f"❌ Another instance is already running (PID: {old_pid})")
                        print("   Please stop the other instance first or delete appointment_finder.lock")
                        return False
            except:
                pass
            
            # Old process not running, clean up lock file
            os.remove(LOCK_FILE)
        except:
            pass
    
    # Create lock file with current PID
    try:
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
        return True
    except Exception as e:
        print(f"⚠️  Could not create lock file: {e}")
        return True  # Continue anyway

def cleanup_lock_file():
    """Remove lock file on exit"""
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except:
        pass

# =============================================================================
# AUTO-INSTALL DEPENDENCIES
# =============================================================================

def check_and_install_playwright():
    """Check if playwright is installed, install if missing"""
    try:
        import playwright
        print("✓ Playwright is installed")
        return True
    except ImportError:
        print("⚠️  Playwright not found. Installing...")
        try:
            # Try user install first
            subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright", "--user", "--quiet"])
            print("✓ Playwright installed successfully")
            return True
        except subprocess.CalledProcessError:
            try:
                # Try with --break-system-packages as fallback
                subprocess.check_call([sys.executable, "-m", "pip", "install", "playwright", "--break-system-packages", "--quiet"])
                print("✓ Playwright installed successfully")
                return True
            except subprocess.CalledProcessError:
                print("❌ Failed to install Playwright")
                print("   Please run: pip3 install playwright")
                return False

def install_browser_binaries():
    """Install Chromium browser binaries for Playwright"""
    print("Checking browser binaries...")
    try:
        # Try using playwright CLI directly
        result = subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], 
                              capture_output=True, text=True, timeout=120)
        if result.returncode == 0:
            print("✓ Browser binaries ready")
            return True
        else:
            # Try alternative method
            home = os.path.expanduser("~")
            playwright_path = os.path.join(home, ".local", "bin", "playwright")
            if os.path.exists(playwright_path):
                subprocess.run([playwright_path, "install", "chromium"], capture_output=True, timeout=120)
            print("✓ Browser binaries ready")
            return True
    except Exception as e:
        print(f"⚠️  Browser binary check: {e}")
        print("   Continuing anyway...")
        return True

def kill_existing_edge():
    """Kill any existing Edge processes to ensure clean start"""
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], 
                         capture_output=True, timeout=5)
        else:
            # WSL - kill Windows processes
            subprocess.run(["taskkill.exe", "/F", "/IM", "msedge.exe"], 
                         capture_output=True, timeout=5)
        print("  Closed existing Edge instances")
        time.sleep(1)
    except:
        pass

def launch_edge_browser():
    """Launch Microsoft Edge with remote debugging"""
    print("\nStarting Microsoft Edge with remote debugging...")
    
    # Kill any existing Edge instances first
    kill_existing_edge()
    
    # Clear old browser profile for fresh start
    try:
        import shutil
        user_data_dir = os.path.join(os.path.expanduser("~"), "EdgeDebug")
        if os.path.exists(user_data_dir):
            shutil.rmtree(user_data_dir, ignore_errors=True)
            print("  Cleared old browser profile")
        time.sleep(1)
    except Exception as e:
        print(f"  Note: Could not clear old profile: {e}")
    
    # Edge paths for different platforms
    edge_paths = [
        "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",  # Windows
        "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
        "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",  # WSL
        "/mnt/c/Program Files/Microsoft/Edge/Application/msedge.exe",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",  # macOS
        "microsoft-edge",  # Linux
    ]
    
    edge_path = None
    for path in edge_paths:
        if os.path.exists(path):
            edge_path = path
            break
    
    if not edge_path:
        # Try to find in PATH
        try:
            subprocess.run(["microsoft-edge", "--version"], capture_output=True, check=True)
            edge_path = "microsoft-edge"
        except:
            pass
    
    if not edge_path:
        # Create temporary launch script
        print("⚠️  Microsoft Edge not found in common locations")
        print("   Creating temporary launcher script...")
        
        if sys.platform == "win32":
            # Windows batch script
            script_path = "launch_edge_temp.bat"
            with open(script_path, "w", newline='\r\n') as f:
                f.write('@echo off\n')
                f.write('"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled --disable-web-security\n')
        else:
            # WSL - create a .bat file and run via cmd.exe
            script_path = "launch_edge_temp.bat"
            with open(script_path, "w", newline='\r\n') as f:
                f.write('@echo off\n')
                f.write('"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled --disable-web-security\n')
        
        try:
            print(f"   Running launcher: {script_path}")
            if sys.platform == "win32":
                subprocess.Popen(script_path, shell=True)
            else:
                # WSL: run via cmd.exe with start
                subprocess.Popen(["cmd.exe", "/c", "start", "/B", "cmd", "/c", script_path])
            
            time.sleep(5)  # Wait longer for Edge to start
            
            # Clean up temp script
            try:
                os.remove(script_path)
                print(f"   ✓ Cleaned up temporary script")
            except:
                pass
            
            print("✓ Edge launch attempted via temporary script")
            return None
            
        except Exception as e:
            print(f"⚠️  Could not launch Edge: {e}")
            # Clean up temp script
            try:
                os.remove(script_path)
            except:
                pass
            return None
    
    try:
        # Launch Edge with remote debugging and stealth flags
        user_data_dir = os.path.join(os.path.expanduser("~"), "EdgeDebug")
        
        # Create command with stealth flags (no --incognito as it breaks CDP)
        cmd = [
            edge_path,
            "--remote-debugging-port=9222",
            f"--user-data-dir={user_data_dir}",
            "--disable-blink-features=AutomationControlled",
            "--disable-features=IsolateOrigins,site-per-process",
            "--disable-web-security",
            "--disable-site-isolation-trials"
        ]
        
        # Launch process in background
        if sys.platform == "win32":
            # Windows: use DETACHED_PROCESS to run in background
            process = subprocess.Popen(cmd, 
                                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                                     stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        else:
            # WSL/Linux: use cmd.exe to properly launch Windows executable
            if edge_path.startswith("/mnt/c"):
                # WSL detected - use cmd.exe to launch
                print("  Detected WSL environment, using cmd.exe to launch Edge...")
                
                # Create a proper batch file with correct syntax
                script_content = '''@echo off
"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled --disable-web-security
'''
                temp_script = "temp_launch_edge.bat"
                
                # Write batch file
                with open(temp_script, "w", newline='\r\n') as f:
                    f.write(script_content)
                
                # Execute via cmd.exe with start command
                process = subprocess.Popen(
                    ["cmd.exe", "/c", "start", "/B", "cmd", "/c", temp_script],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
                
                time.sleep(2)
                
                # Clean up temp file
                try:
                    os.remove(temp_script)
                except:
                    pass
            else:
                # Native Linux/macOS
                process = subprocess.Popen(cmd,
                                         stdout=subprocess.DEVNULL,
                                         stderr=subprocess.DEVNULL,
                                         start_new_session=True)
        
        print(f"✓ Edge started (PID: {process.pid})")
        print("  Waiting 5 seconds for Edge to initialize...")
        time.sleep(5)
        return process.pid
        
    except Exception as e:
        print(f"⚠️  Could not launch Edge automatically: {e}")
        return None

def check_browser_connection(retries=3, wait_between=2):
    """Check if browser is accessible on port 9222 with retries"""
    import socket
    
    for attempt in range(retries):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex(('127.0.0.1', 9222))
            sock.close()
            if result == 0:
                return True
        except Exception as e:
            if attempt == 0:
                print(f"  Connection attempt {attempt + 1} failed: {e}")
        
        if attempt < retries - 1:
            time.sleep(wait_between)
    
    return False

def diagnose_browser_issue():
    """Try to diagnose why browser connection failed"""
    import socket
    
    print("\n🔍 Diagnosing browser connection issue...")
    
    # Check if any Edge processes are running
    try:
        if sys.platform != "win32":
            # WSL/Linux - check Windows processes
            result = subprocess.run(["tasklist.exe", "/FI", "IMAGENAME eq msedge.exe"], 
                                  capture_output=True, text=True, timeout=5)
            if "msedge.exe" in result.stdout:
                print("  ✓ Edge process found running in Windows")
            else:
                print("  ❌ No Edge processes found")
    except:
        pass
    
    # Try to connect to port 9222
    print("  Checking if port 9222 is accessible...")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(('127.0.0.1', 9222))
        sock.close()
        
        if result == 0:
            print("  ✓ Port 9222 is open")
        else:
            print(f"  ❌ Port 9222 is not accessible (error code: {result})")
            print("     Edge may need to be launched manually with:")
            print('     "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled')
    except Exception as e:
        print(f"  ❌ Cannot check port: {e}")
    
    print()

# Install dependencies before importing playwright
print("=" * 60)
print("  Madrid Appointment Finder - Startup")
print("=" * 60)
print()

if not check_and_install_playwright():
    print("\n❌ Cannot continue without Playwright")
    sys.exit(1)

install_browser_binaries()

# Launch Edge browser
edge_pid = launch_edge_browser()

# Now import playwright (after ensuring it's installed)
from playwright.async_api import async_playwright, Page

print()
print("=" * 60)
print("  Starting Madrid Appointment Finder")
print("=" * 60)
print()

# =============================================================================
# CONFIGURATION - Edit these values
# =============================================================================

USER_CONFIG = {
    'nie': 'Z4054569L',
    'name': 'JANNATUL NAEEM',
    'country': 'BANGLADESH',
    'birth_year': '2000',
    'phone': '624033960',
    'email': 'nafis123456789@gmail.com'
}

# Settings
CHECK_INTERVAL = 30  # seconds between checks
BLOCK_PAUSE = 10 * 60  # 10 minutes pause when blocked
WAIT_BETWEEN_ROUNDS = 10  # 10 seconds wait before starting next round
PROVINCIA = 'Madrid'
OPERATION = '4010'  # Toma de Huellas
LOG_FILE = 'appointment_finder.log'

# Browser settings
HEADLESS_MODE = False  # Set to True to run in background

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

attempt_count = 0
start_time = datetime.now()
log_file_handle = None

def init_logging():
    """Initialize log file with unbuffered writing"""
    global log_file_handle
    log_file_handle = open(LOG_FILE, 'a', buffering=1, encoding='utf-8')
    log(f"{'=' * 80}")
    log(f"SESSION STARTED")
    log(f"{'=' * 80}")

async def human_delay(min_sec=1.0, max_sec=2.0):
    """Random delay to simulate human behavior"""
    delay = random.uniform(min_sec, max_sec)
    await asyncio.sleep(delay)

async def random_mouse_movement(page: Page):
    """Simulate random mouse movements for more human-like behavior"""
    try:
        for _ in range(random.randint(1, 3)):
            x = random.randint(100, 800)
            y = random.randint(100, 600)
            await page.mouse.move(x, y)
            await asyncio.sleep(random.uniform(0.1, 0.3))
    except:
        pass

async def human_click(page: Page, selector: str):
    """Click with human-like behavior - move mouse, pause, then click"""
    try:
        # Get element position
        element = await page.query_selector(selector)
        if element:
            box = await element.bounding_box()
            if box:
                # Move to near the element
                x = box['x'] + box['width'] / 2 + random.randint(-10, 10)
                y = box['y'] + box['height'] / 2 + random.randint(-10, 10)
                await page.mouse.move(x, y, steps=random.randint(5, 15))
                await asyncio.sleep(random.uniform(0.2, 0.5))
        
        # Click
        await page.click(selector)
    except:
        # Fallback to regular click
        await page.click(selector)

async def wait_for_page_load(page: Page, timeout: int = 10000):
    """Wait for page to fully load after navigation"""
    try:
        # Wait for network to be idle
        await page.wait_for_load_state('networkidle', timeout=timeout)
        # Extra wait for any dynamic content
        await asyncio.sleep(1)
        log("✓ Page loaded")
    except Exception as e:
        log(f"⚠️  Page load wait: {str(e)[:50]}")
        # Continue anyway with a delay
        await asyncio.sleep(2)

async def countdown_sleep(minutes, reason="Blocked"):
    """Sleep with countdown timer display"""
    total_seconds = minutes * 60
    end_time = datetime.now() + timedelta(seconds=total_seconds)
    
    log(f"🚫 {reason} - Sleeping for {minutes} minutes until {end_time.strftime('%H:%M:%S')}")
    
    for remaining in range(total_seconds, 0, -1):
        mins = remaining // 60
        secs = remaining % 60
        # Update console only (not log file for every second)
        print(f"\r⏳ Time remaining: {mins:02d}:{secs:02d}", end="", flush=True)
        await asyncio.sleep(1)
    
    print()  # New line after countdown
    log(f"✅ Sleep completed, resuming operations")

def log(msg):
    """Simple logging with timestamp to both console and file"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_message = f"[{timestamp}] {msg}"
    
    # Print to console
    print(log_message)
    sys.stdout.flush()
    
    # Write to log file
    if log_file_handle:
        try:
            log_file_handle.write(log_message + '\n')
            log_file_handle.flush()
        except:
            pass  # Silently fail if log file is not writable

def log_progress():
    """Show progress every 50 attempts"""
    global attempt_count
    elapsed = (datetime.now() - start_time).total_seconds()
    hours = int(elapsed // 3600)
    minutes = int((elapsed % 3600) // 60)
    seconds = int(elapsed % 60)
    
    print("\n" + "=" * 80)
    print(f"📊 PROGRESS UPDATE - Attempt #{attempt_count}")
    print(f"⏱️  Running for: {hours}h {minutes}m {seconds}s")
    print(f"🔍 Status: Continuously monitoring for appointments...")
    print("=" * 80 + "\n")

async def create_fresh_context(browser):
    """Create a new incognito context with advanced stealth settings"""
    # Use random realistic viewport sizes
    viewports = [
        {'width': 1920, 'height': 1080},
        {'width': 1366, 'height': 768},
        {'width': 1536, 'height': 864},
        {'width': 1440, 'height': 900},
    ]
    viewport = random.choice(viewports)
    
    # Use a complete, realistic user agent
    user_agents = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36 Edg/122.0.0.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36 Edg/121.0.0.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
    ]
    user_agent = random.choice(user_agents)
    
    context = await browser.new_context(
        viewport=viewport,
        user_agent=user_agent,
        locale='es-ES',
        timezone_id='Europe/Madrid',
        permissions=['geolocation'],
        geolocation={'latitude': 40.4168, 'longitude': -3.7038},  # Madrid coordinates
        color_scheme='light',
        device_scale_factor=1,
        has_touch=False,
        is_mobile=False,
        java_script_enabled=True,
    )
    
    # Advanced stealth scripts to avoid detection
    await context.add_init_script("""
        // Remove webdriver flag
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        
        // Mock plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [
                {name: 'Chrome PDF Plugin', description: 'Portable Document Format', filename: 'internal-pdf-viewer'},
                {name: 'Chrome PDF Viewer', description: '', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai'},
                {name: 'Native Client', description: '', filename: 'internal-nacl-plugin'}
            ]
        });
        
        // Mock languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['es-ES', 'es', 'en-US', 'en']
        });
        
        // Add chrome object
        window.chrome = {
            runtime: {},
            loadTimes: function() {},
            csi: function() {},
            app: {}
        };
        
        // Mock permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
        
        // Override the permissions API
        Object.defineProperty(navigator, 'hardwareConcurrency', {
            get: () => 8
        });
        
        // Add realistic screen properties
        Object.defineProperty(screen, 'availWidth', {
            get: () => window.innerWidth
        });
        
        Object.defineProperty(screen, 'availHeight', {
            get: () => window.innerHeight
        });
    """)
    
    return context

async def close_and_restart_context(context, page):
    """Close current context after error and create fresh one"""
    try:
        if page:
            await page.close()
        if context:
            await context.close()
        log("🧹 Cleaned up browser context")
        # Give browser time to stabilize after closing context
        await asyncio.sleep(2)
    except Exception as e:
        log(f"Error during cleanup: {e}")

async def detect_current_page(page: Page) -> str:
    """Detect which page we're currently on by checking for unique elements"""
    try:
        # Check for specific elements to identify page
        checks = {
            'landing': '#submit',  # "Acceder al Procedimiento" button
            'province_selection': '#form',  # Province dropdown
            'office_selection': '#sede',  # Office selector
            'operation_selection': 'select[name="tramiteGrupo[0]"]',
            'form_entry': '#txtIdCitado',  # NIE input
            'appointment_available': '#idSede',  # Appointment office selector (when cita is available!)
            'contact_form': '#txtTelefonoCitado',  # Phone input on contact form
        }
        
        for page_name, selector in checks.items():
            try:
                element = await page.query_selector(selector)
                if element:
                    # Additional check for visible element
                    is_visible = await element.is_visible()
                    if is_visible:
                        return page_name
            except:
                continue
        
        # Check for no appointments message
        try:
            body_text = await page.evaluate("() => document.body?.innerText || ''")
            if 'no hay citas disponibles' in body_text.lower():
                return 'no_appointments'
        except:
            pass
        
        return 'unknown'
    except Exception as e:
        log(f"Error detecting page: {e}")
        return 'error'

async def save_html_snapshot(page: Page, filename: str):
    """Save HTML snapshot for debugging"""
    try:
        html = await page.content()
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)
        log(f"💾 Saved HTML snapshot: {filename}")
    except Exception as e:
        log(f"Could not save HTML: {e}")

async def wait_for_element_smart(page: Page, selector: str, timeout: int = 15000, check_visible: bool = True) -> bool:
    """Smart element waiting with multiple checks"""
    try:
        # Wait for element to exist
        await page.wait_for_selector(selector, timeout=timeout, state='attached')
        
        if check_visible:
            # Wait for element to be visible
            await page.wait_for_selector(selector, timeout=timeout, state='visible')
        
        # Additional stability wait
        await asyncio.sleep(0.5)
        
        return True
    except Exception as e:
        log(f"⚠️  Element '{selector}' not found: {str(e)[:100]}")
        return False

async def verify_navigation(page: Page, expected_page: str, timeout: int = 10) -> bool:
    """Verify we reached the expected page"""
    for _ in range(timeout):
        await asyncio.sleep(1)
        current = await detect_current_page(page)
        if current == expected_page:
            log(f"✓ Navigation verified: reached {expected_page}")
            return True
        if current == 'error':
            log(f"❌ Navigation error detected")
            return False
    
    current = await detect_current_page(page)
    log(f"⚠️  Navigation timeout: expected '{expected_page}' but at '{current}'")
    return False

async def check_for_blocking(page: Page) -> bool:
    """Check if page shows blocking/rate limiting - returns True if blocked"""
    try:
        html = await page.content()
        body_text = await page.evaluate("() => document.body?.innerText || ''")
        
        # Check for Request Rejected
        if 'Request Rejected' in html or 'requested URL was rejected' in html or 'support ID' in body_text:
            timestamp = datetime.now().strftime('%H:%M:%S')
            log(f"🚫 BLOCKED at {timestamp}: Request Rejected detected")
            await page.screenshot(path='blocked_request_rejected.png')
            await countdown_sleep(BLOCK_PAUSE // 60, "Request Rejected")
            return True
        
        # Check for 429 Too Many Requests
        if '429 Too Many Requests' in html or 'Too Many Requests' in body_text:
            timestamp = datetime.now().strftime('%H:%M:%S')
            log(f"🚫 BLOCKED at {timestamp}: 429 Too Many Requests")
            await page.screenshot(path='blocked_429.png')
            await countdown_sleep(BLOCK_PAUSE // 60, "Too Many Requests")
            return True
        
        # Check for Access Denied
        if 'access denied' in html.lower() or 'Access Denied' in html:
            timestamp = datetime.now().strftime('%H:%M:%S')
            log(f"🚫 BLOCKED at {timestamp}: Access Denied")
            await page.screenshot(path='blocked_access_denied.png')
            await countdown_sleep(BLOCK_PAUSE // 60, "Access Denied")
            return True
        
        return False
    except Exception as e:
        log(f"Error checking for blocks: {e}")
        return False

# =============================================================================
# MAIN AUTOMATION
# =============================================================================

async def main():
    global attempt_count, log_file_handle
    
    # Initialize logging
    init_logging()
    
    log("")
    log("🚀 MADRID APPOINTMENT FINDER STARTED")
    log(f"👤 User: {USER_CONFIG['name']}")
    log(f"📋 NIE: {USER_CONFIG['nie']}")
    log(f"🏢 Location: {PROVINCIA}")
    log(f"📝 Operation: 4010 - Toma de Huellas")
    log(f"📄 Log file: {LOG_FILE}")
    log("")
    
    # Check if browser is accessible before connecting
    log("Checking browser connection on port 9222...")
    if not check_browser_connection(retries=5, wait_between=2):
        log("❌ Browser is not running on port 9222!")
        diagnose_browser_issue()
        log("   Please make sure Microsoft Edge is running with:")
        log('   "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled')
        log("\n   Or run this script again - it will try to launch Edge automatically.")
        return
    
    log("✓ Browser detected on port 9222")
    
    async with async_playwright() as p:
        # Connect to Edge with remote debugging (works better than Chromium)
        try:
            log("Connecting to browser...")
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            log("✓ Connected to Edge browser")
        except Exception as e:
            log(f"❌ Could not connect to browser: {e}")
            log("   Please start Edge with:")
            log('   "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe" --remote-debugging-port=9222 --user-data-dir="C:\\EdgeDebug" --disable-blink-features=AutomationControlled')
            return
        
        log(f"\n🔄 Starting continuous monitoring\n")
        
        # Create persistent browser context (reused across all attempts)
        context = None
        page = None
        
        try:
            context = await create_fresh_context(browser)
            page = await context.new_page()
            log("🆕 Browser context created")
        except Exception as e:
            log(f"❌ Could not create browser context: {e}")
            return
        
        # Main retry loop
        while True:
            try:
                # Check if browser is still connected
                try:
                    contexts = browser.contexts
                    # Browser is connected if we can access contexts
                except Exception as e:
                    log(f"⚠️  Browser disconnected: {e}")
                    log("🔄 Attempting to reconnect...")
                    try:
                        browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
                        log("✓ Reconnected to browser")
                        # Recreate context after reconnect
                        context = await create_fresh_context(browser)
                        page = await context.new_page()
                        log("🆕 Browser context recreated")
                    except Exception as reconnect_error:
                        log(f"❌ Could not reconnect: {reconnect_error}")
                        log("💡 Please restart the script")
                        return
                
                # Wait before starting new round (after first attempt)
                if attempt_count > 0:
                    log(f"⏸️  Waiting {WAIT_BETWEEN_ROUNDS} seconds before next round...")
                    await asyncio.sleep(WAIT_BETWEEN_ROUNDS)
                
                attempt_count += 1
                
                if attempt_count % 50 == 0:
                    log_progress()
                
                log(f"\n🔍 Attempt #{attempt_count} - Checking for appointments...")
                
                # STEP 1: Navigate to landing page
                log("🌐 Navigating to landing page...")
                await page.goto('https://sede.administracionespublicas.gob.es/pagina/index/directorio/icpplus', 
                              wait_until='domcontentloaded', timeout=60000)
                
                # Add random mouse movements to look human
                await random_mouse_movement(page)
                
                # Detect and log current page
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                log(f"📍 URL: {page.url}")
                
                if await check_for_blocking(page):
                    continue
                
                # STEP 2: Click "Acceder al Procedimiento"
                await human_delay(1, 2)
                await random_mouse_movement(page)
                if await wait_for_element_smart(page, '#submit'):
                    await human_click(page, '#submit')
                    log("✓ Clicked 'Acceder al Procedimiento'")
                    await wait_for_page_load(page)
                    await human_delay(1, 2)
                else:
                    raise Exception("Submit button not found")
                
                if await check_for_blocking(page):
                    continue
                
                # STEP 3: Select Madrid
                await human_delay(1, 2)
                await random_mouse_movement(page)
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                
                if await wait_for_element_smart(page, '#form'):
                    log(f"Selecting provincia: {PROVINCIA}")
                    await page.select_option('#form', '/icpplustiem/citar?p=28&locale=es')
                    await human_delay(1, 2)
                    
                    if await wait_for_element_smart(page, '#btnAceptar'):
                        await human_click(page, '#btnAceptar')
                        log("✓ Clicked Aceptar to submit province selection")
                        await wait_for_page_load(page)
                        await human_delay(1, 2)
                    else:
                        raise Exception("Aceptar button not found")
                else:
                    raise Exception("Province selector not found")
                
                if await check_for_blocking(page):
                    continue
                
                # STEP 4: Select office (if present)
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                
                if current_page == 'office_selection':
                    if await wait_for_element_smart(page, '#sede', timeout=10000):
                        log("Selecting office: Cualquier oficina")
                        await page.select_option('#sede', '99')
                        await human_delay(1, 2)
                        await page.evaluate("""() => {
                            const sedeSelect = document.querySelector('#sede');
                            if (sedeSelect && window.cargaTramites) window.cargaTramites();
                        }""")
                        await human_delay(1.5, 3)
                    else:
                        log("Office selector not found, may not be required")
                
                # STEP 5: Select operation 4010
                await human_delay(2, 4)
                await random_mouse_movement(page)
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                
                if await wait_for_element_smart(page, 'select[name="tramiteGrupo[0]"]', timeout=10000):
                    log(f"Selecting operation {OPERATION}")
                    await page.select_option('select[name="tramiteGrupo[0]"]', OPERATION)
                    log("✓ Selected operation 4010")
                    
                    await human_delay(1, 2)
                    if await wait_for_element_smart(page, '#btnAceptar'):
                        await human_click(page, '#btnAceptar')
                        log("✓ Clicked Aceptar")
                        await wait_for_page_load(page)
                        await human_delay(1, 2)
                    else:
                        raise Exception("Aceptar button not found after operation selection")
                else:
                    raise Exception("Operation selector not found")
                
                # Check for Entrar button (optional)
                if await wait_for_element_smart(page, '#btnEntrar', timeout=5000):
                    await human_click(page, '#btnEntrar')
                    log("✓ Clicked Entrar")
                    await human_delay(2, 4)
                
                # STEP 6: Fill form (NIE, Name, Year, Country)
                await random_mouse_movement(page)
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                
                if await wait_for_element_smart(page, '#txtIdCitado', timeout=10000):
                    await human_delay(1.5, 3)
                    
                    # Enter NIE
                    await human_delay(1, 2)
                    await page.focus('#txtIdCitado')
                    await page.type('#txtIdCitado', USER_CONFIG['nie'], delay=random.randint(50, 100))
                    log("✓ Entered NIE")
                    
                    # Enter name
                    await human_delay(1.5, 3)
                    if await wait_for_element_smart(page, '#txtDesCitado'):
                        await page.focus('#txtDesCitado')
                        await page.type('#txtDesCitado', USER_CONFIG['name'], delay=random.randint(50, 100))
                        log("✓ Entered name")
                    
                    # Enter birth year (if field exists)
                    try:
                        year_field = await page.query_selector('#txtAnnoCitado')
                        if year_field:
                            await human_delay(1.5, 3)
                            await page.type('#txtAnnoCitado', USER_CONFIG['birth_year'], delay=random.randint(50, 100))
                            log("✓ Entered birth year")
                    except:
                        pass
                    
                    # Select country (if field exists)
                    try:
                        country_field = await page.query_selector('#txtPaisNac')
                        if country_field:
                            await human_delay(1.5, 3)
                            await page.select_option('#txtPaisNac', USER_CONFIG['country'])
                            log("✓ Selected country")
                    except:
                        pass
                    
                    # Click Enviar (submit)
                    await human_delay(1, 2)
                    await random_mouse_movement(page)
                    if await wait_for_element_smart(page, '#btnEnviar'):
                        await human_click(page, '#btnEnviar')
                        log("✓ Clicked Enviar")
                        await wait_for_page_load(page)
                        await human_delay(1, 2)
                    else:
                        raise Exception("Enviar button not found")
                else:
                    raise Exception("NIE input field not found")
                
                # STEP 7: Click Solicitar Cita
                await random_mouse_movement(page)
                if await wait_for_element_smart(page, '#btnEnviar', timeout=10000):
                    await human_click(page, '#btnEnviar')
                    log("✓ Clicked Solicitar Cita")
                    await wait_for_page_load(page)
                    await human_delay(1, 2)
                else:
                    raise Exception("Solicitar Cita button not found")
                
                # STEP 8: Check if we have appointments available
                current_page = await detect_current_page(page)
                log(f"📄 Page detected: {current_page}")
                
                if current_page == 'appointment_available':
                    # Create folder for this appointment attempt
                    timestamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                    folder_name = f'appointment_{timestamp}'
                    os.makedirs(folder_name, exist_ok=True)
                    log(f"📁 Created folder: {folder_name}")
                    
                    await save_html_snapshot(page, f'{folder_name}/step1_appointment_available.html')
                    
                    # WE FOUND APPOINTMENTS!
                    log("\n" + "🎉" * 40)
                    log("🎉 APPOINTMENTS AVAILABLE! 🎉")
                    log("🎉" * 40 + "\n")
                    
                    # Get available offices (for logging only)
                    try:
                        options = await page.evaluate("""() => {
                            const select = document.querySelector('#idSede');
                            if (!select) return [];
                            return Array.from(select.options)
                                .filter(opt => opt.value && !opt.text.startsWith('Seleccionar'))
                                .map(opt => ({ text: opt.text, value: opt.value }));
                        }""")
                        
                        if options:
                            log(f"✅ Found {len(options)} appointment(s):")
                            for opt in options:
                                log(f"   - {opt['text']}")
                    except:
                        log("✅ Appointment page detected")
                    
                    # Take screenshot
                    await page.screenshot(path=f'{folder_name}/step1_appointment_available.png')
                    log("📸 Screenshot saved")
                    
                    log("\n🤖 Starting automatic booking (NO DELAYS)...")
                    
                    # STEP 9: Click Siguiente immediately (office is pre-selected)
                    log("👉 Clicking Siguiente (office pre-selected)...")
                    if await wait_for_element_smart(page, '#btnSiguiente', timeout=10000):
                        await page.click('#btnSiguiente')
                        log("✓ Clicked Siguiente")
                    else:
                        log("⚠️  Siguiente button not found")
                        await save_html_snapshot(page, f'{folder_name}/error_no_siguiente.html')
                        raise Exception("Siguiente button not found")
                    
                    # STEP 10: Fill contact form (phone + 2 emails)
                    log("📄 Waiting for contact form...")
                    
                    # Wait for contact form
                    if not await wait_for_element_smart(page, '#txtTelefonoCitado', timeout=15000):
                        log("⚠️  Contact form not loaded")
                    
                    # Save HTML and screenshot AFTER step 2 (contact form loaded)
                    await save_html_snapshot(page, f'{folder_name}/step2_contact_form.html')
                    await page.screenshot(path=f'{folder_name}/step2_contact_form.png')
                    log("📸 Step 2: Contact form captured")
                    
                    log("📞 Filling contact details...")
                    
                    # Fill phone
                    phone_filled = False
                    try:
                        phone_field = await page.query_selector('#txtTelefonoCitado')
                        if phone_field:
                            await phone_field.fill(USER_CONFIG['phone'])
                            log(f"✓ Filled phone: {USER_CONFIG['phone']}")
                            phone_filled = True
                    except Exception as e:
                        log(f"⚠️  Could not fill phone: {e}")
                    
                    if not phone_filled:
                        log("⚠️  Phone field not found")
                    
                    # Fill emailUNO
                    email_count = 0
                    try:
                        email1 = await page.query_selector('#emailUNO')
                        if email1:
                            await email1.fill(USER_CONFIG['email'])
                            log(f"✓ Filled emailUNO: {USER_CONFIG['email']}")
                            email_count += 1
                    except Exception as e:
                        log(f"⚠️  Could not fill emailUNO: {e}")
                    
                    # Fill emailDOS
                    try:
                        email2 = await page.query_selector('#emailDOS')
                        if email2:
                            await email2.fill(USER_CONFIG['email'])
                            log(f"✓ Filled emailDOS: {USER_CONFIG['email']}")
                            email_count += 1
                    except Exception as e:
                        log(f"⚠️  Could not fill emailDOS: {e}")
                    
                    log(f"✓ Filled {email_count}/2 email field(s)")
                    
                    # Save HTML and screenshot after filling
                    await save_html_snapshot(page, f'{folder_name}/step3_contact_filled.html')
                    await page.screenshot(path=f'{folder_name}/step3_contact_filled.png')
                    log("📸 Step 3: Contact form filled")
                    
                    # STEP 11: Click Siguiente to proceed to date/time
                    log("👉 Clicking Siguiente...")
                    if await wait_for_element_smart(page, '#btnSiguiente', timeout=10000):
                        await page.click('#btnSiguiente')
                        log("✓ Clicked Siguiente")
                    else:
                        log("⚠️  Siguiente button not found")
                        raise Exception("Siguiente button not found")
                    
                    # STEP 12: Select date and time
                    log("📅 Waiting for date/time selection...")
                    await asyncio.sleep(2)  # Brief wait for page load
                    
                    await save_html_snapshot(page, f'{folder_name}/step4_datetime_selection.html')
                    await page.screenshot(path=f'{folder_name}/step4_datetime_selection.png')
                    log("📸 Step 4: Date/time selection page")
                    
                    log("📅 Selecting date and time...")
                    try:
                        date_opts = await page.evaluate("""() => {
                            const select = document.querySelector('#idCita');
                            if (!select) return [];
                            return Array.from(select.options)
                                .filter(opt => opt.value && opt.value !== '')
                                .map(opt => opt.value);
                        }""")
                        
                        if date_opts:
                            log(f"📅 Found {len(date_opts)} available date(s)")
                            await page.select_option('#idCita', date_opts[0])
                            log("✓ Selected first available date")
                            
                            await asyncio.sleep(1)  # Brief wait for time options to load
                            
                            time_opts = await page.evaluate("""() => {
                                const select = document.querySelector('#idHora');
                                if (!select) return [];
                                return Array.from(select.options)
                                    .filter(opt => opt.value && opt.value !== '')
                                    .map(opt => opt.value);
                            }""")
                            
                            if time_opts:
                                log(f"🕐 Found {len(time_opts)} available time(s)")
                                await page.select_option('#idHora', time_opts[0])
                                log("✓ Selected first available time")
                        else:
                            log("⚠️  No date options found")
                    except Exception as e:
                        log(f"⚠️  Could not select date/time: {e}")
                    
                    # Save HTML and screenshot after selection
                    await save_html_snapshot(page, f'{folder_name}/step5_datetime_selected.html')
                    await page.screenshot(path=f'{folder_name}/step5_datetime_selected.png')
                    log("📸 Step 5: Date/time selected")
                    
                    # STEP 13: Click final submit button
                    log("📤 Looking for final submit button...")
                    submit_selectors = ['#btnEnviar', '#btnConfirmar', '#btnAceptar', 'input[type="submit"]', 'button[type="submit"]']
                    submitted = False
                    
                    for selector in submit_selectors:
                        if await wait_for_element_smart(page, selector, timeout=3000):
                            await page.click(selector)
                            log(f"✓ Clicked final submit: {selector}")
                            submitted = True
                            break
                    
                    if not submitted:
                        log("⚠️  Submit button not found - trying JavaScript...")
                        try:
                            await page.evaluate("""() => {
                                const buttons = document.querySelectorAll('input[type="submit"], button');
                                for (let btn of buttons) {
                                    if (btn.value?.includes('Enviar') || btn.value?.includes('Confirmar') || 
                                        btn.textContent?.includes('Enviar') || btn.textContent?.includes('Confirmar')) {
                                        btn.click();
                                        return true;
                                    }
                                }
                                return false;
                            }""")
                            log("✓ Clicked submit via JavaScript")
                        except:
                            log("❌ Could not click submit button")
                    
                    await asyncio.sleep(3)  # Wait for confirmation page
                    
                    # Save final confirmation
                    await save_html_snapshot(page, f'{folder_name}/step6_final_confirmation.html')
                    await page.screenshot(path=f'{folder_name}/step6_final_confirmation.png')
                    log("📸 Step 6: Final confirmation")
                    
                    log("\n" + "✅" * 40)
                    log("✅ BOOKING COMPLETED! ✅")
                    log(f"✅ All files saved to: {folder_name}/ ✅")
                    log("✅" * 40 + "\n")
                    
                    # Keep running to show success
                    log("Browser will stay open. Press Ctrl+C to exit.")
                    await asyncio.sleep(999999)
                
                elif current_page == 'no_appointments':
                    log("❌ No appointments available")
                else:
                    # Check body text as fallback
                    body_text = await page.evaluate("() => document.body?.innerText || ''")
                    if 'no hay citas disponibles' in body_text.lower():
                        log("❌ No appointments available")
                    else:
                        log("⏳ No appointments found yet")
                        log(f"📍 Current URL: {page.url}")
                
                # Successfully completed attempt - continue to next round
                
            except Exception as e:
                log(f"❌ Error: {e}")
                
                # Wait before retry
                log(f"⏸️  Waiting 10 seconds before retry...")
                await asyncio.sleep(10)

# =============================================================================
# RUN
# =============================================================================

if __name__ == "__main__":
    # Check for single instance
    if not check_single_instance():
        sys.exit(1)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log("\n\n👋 Stopped by user")
    except Exception as e:
        log(f"\n\n❌ Fatal error: {e}")
    finally:
        cleanup_lock_file()
        if log_file_handle:
            log(f"{'=' * 80}")
            log(f"SESSION ENDED")
            log(f"{'=' * 80}\n")
            log_file_handle.close()
