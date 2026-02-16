gparse
import requests
import json
import sys
import os
import socket
import subprocess
import platform
import re
from datetime import datetime
from pathlib import Path

# Colorama untuk warna (bisa dimatikan via config)
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    # Dummy class
    class Fore:
        RED = GREEN = YELLOW = CYAN = MAGENTA = BLUE = WHITE = ''
    class Style:
        BRIGHT = RESET_ALL = ''

# ==================== CONFIGURATION ====================
CONFIG_FILE = "ip_tracker_config.json"

DEFAULT_CONFIG = {
    "colorama": "on",
    "whois": "on",
    "ping": "on",
    "blacklist": "on",
    "default_ping_count": 4,
    "timeout": 5,
    "save_history": True,
    "max_history": 100
}

class ConfigManager:
    """Manajemen konfigurasi aplikasi"""
    
    def __init__(self):
        self.config = self.load_config()
        
    def load_config(self):
        """Load konfigurasi dari file"""
        try:
            if os.path.exists(CONFIG_FILE):
                with open(CONFIG_FILE, 'r') as f:
                    config = json.load(f)
                    # Merge dengan default config
                    return {**DEFAULT_CONFIG, **config}
            else:
                self.save_config(DEFAULT_CONFIG)
                return DEFAULT_CONFIG.copy()
        except Exception as e:
            print(f"⚠️  Error load config: {e}, menggunakan default")
            return DEFAULT_CONFIG.copy()
    
    def save_config(self, config):
        """Simpan konfigurasi ke file"""
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(config, f, indent=2)
            return True
        except Exception as e:
            print(f"❌ Gagal menyimpan config: {e}")
            return False
    
    def get(self, key, default=None):
        """Get nilai config"""
        return self.config.get(key, default)
    
    def set(self, key, value):
        """Set nilai config"""
        self.config[key] = value
        return self.save_config(self.config)
    
    def is_enabled(self, feature):
        """Cek apakah fitur diaktifkan"""
        return self.config.get(feature, "on").lower() == "on"

# ==================== COLOR MANAGER ====================
class ColorManager:
    """Manajemen warna dengan fitur on/off"""
    
    def __init__(self, config):
        self.config = config
        self.colorama_enabled = config.is_enabled("colorama") and COLORAMA_AVAILABLE
    
    def red(self, text):
        return f"{Fore.RED}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def green(self, text):
        return f"{Fore.GREEN}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def yellow(self, text):
        return f"{Fore.YELLOW}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def cyan(self, text):
        return f"{Fore.CYAN}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def magenta(self, text):
        return f"{Fore.MAGENTA}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def blue(self, text):
        return f"{Fore.BLUE}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def white(self, text):
        return f"{Fore.WHITE}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def bold(self, text):
        return f"{Style.BRIGHT}{text}{Style.RESET_ALL}" if self.colorama_enabled else text
    
    def print_red(self, text, **kwargs):
        print(self.red(text), **kwargs)
    
    def print_green(self, text, **kwargs):
        print(self.green(text), **kwargs)
    
    def print_yellow(self, text, **kwargs):
        print(self.yellow(text), **kwargs)
    
    def print_cyan(self, text, **kwargs):
        print(self.cyan(text), **kwargs)

# ==================== ASCII ART ====================
ASCII_ART = """
██╗  ██╗████████╗██████╗  █████╗  ██████╗██╗  ██╗
╚██╗██╔╝╚══██╔══╝██╔══██╗██╔══██╗██╔════╝██║ ██╔╝
 ╚███╔╝    ██║   ██████╔╝███████║██║     █████╔╝ 
 ██╔██╗    ██║   ██╔══██╗██╔══██║██║     ██╔═██╗ 
██╔╝ ██╗   ██║   ██║  ██║██║  ██║╚██████╗██║  ██╗
╚═╝  ╚═╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚═╝  ╚═╝
"""

# ==================== BLACKLIST DATABASE ====================
class BlacklistDB:
    """Manajemen database blacklist IP"""
    
    def __init__(self, color):
        self.db_file = "blacklist_ip.txt"
        self.blacklist = set()
        self.color = color
        self.load_db()
    
    def load_db(self):
        """Load blacklist dari file"""
        try:
            if os.path.exists(self.db_file):
                with open(self.db_file, 'r') as f:
                    for line in f:
                        ip = line.strip()
                        if ip and not ip.startswith('#'):
                            self.blacklist.add(ip)
                print(self.color.green(f"✅ Loaded {len(self.blacklist)} IP dari blacklist"))
            else:
                # Buat file contoh
                self.create_sample_db()
        except Exception as e:
            print(self.color.red(f"❌ Error load blacklist: {e}"))
    
    def create_sample_db(self):
        """Buat file blacklist contoh"""
        sample_data = """# Blacklist IP Database
# Format: satu IP per baris
# Contoh IP berbahaya / terblokir
8.8.8.8
1.1.1.1
192.168.1.100
10.0.0.50
# Tambahkan IP lain di sini
"""
        try:
            with open(self.db_file, 'w') as f:
                f.write(sample_data)
            print(self.color.yellow(f"📝 Dibuat file contoh: {self.db_file}"))
        except:
            pass
    
    def add_ip(self, ip):
        """Tambah IP ke blacklist"""
        if self.validate_ip(ip):
            self.blacklist.add(ip)
            self.save_db()
            return True
        return False
    
    def add_from_file(self, filename):
        """Tambah IP dari file ke blacklist"""
        try:
            count = 0
            with open(filename, 'r') as f:
                for line in f:
                    ip = line.strip()
                    if ip and not ip.startswith('#'):
                        if self.validate_ip(ip):
                            self.blacklist.add(ip)
                            count += 1
            
            self.save_db()
            return count
        except Exception as e:
            print(self.color.red(f"❌ Error: {e}"))
            return 0
    
    def remove_ip(self, ip):
        """Hapus IP dari blacklist"""
        if ip in self.blacklist:
            self.blacklist.remove(ip)
            self.save_db()
            return True
        return False
    
    def save_db(self):
        """Simpan blacklist ke file"""
        try:
            with open(self.db_file, 'w') as f:
                f.write("# Blacklist IP Database\n")
                f.write("# Generated: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\n")
                f.write("# Format: satu IP per baris\n\n")
                for ip in sorted(self.blacklist):
                    f.write(ip + "\n")
            return True
        except Exception as e:
            print(self.color.red(f"❌ Gagal menyimpan: {e}"))
            return False
    
    def check_ip(self, ip):
        """Cek apakah IP ada di blacklist"""
        return ip in self.blacklist
    
    def validate_ip(self, ip):
        """Validasi format IP"""
        try:
            socket.inet_aton(ip)
            return True
        except socket.error:
            return False
    
    def get_all(self):
        """Dapatkan semua IP blacklist"""
        return list(self.blacklist)

# ==================== IP TRACKER MAIN CLASS ====================
class IPTrackerPro:
    def __init__(self):
        self.config = ConfigManager()
        self.color = ColorManager(self.config)
        self.blacklist_db = BlacklistDB(self.color)
        self.timeout = self.config.get("timeout", 5)
        self.api_url = "http://ip-api.com/json/"
        
    # ==================== UTILITY FUNCTIONS ====================
    def validate_ip(self, ip):
        """Validasi IP address"""
        try:
            socket.inet_aton(ip)
            return True
        except socket.error:
            return False
    
    def validate_domain(self, domain):
        """Validasi domain name"""
        pattern = r'^([a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
        return re.match(pattern, domain) is not None
    
    def get_ip_from_domain(self, domain):
        """Dapatkan IP dari domain"""
        try:
            ip = socket.gethostbyname(domain)
            return ip
        except socket.gaierror:
            return None
    
    def get_hostname_from_ip(self, ip):
        """Dapatkan hostname dari IP"""
        try:
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except:
            return None
    
    # ==================== TRACK IP ====================
    def track_ip(self, ip_address):
        """Track IP address"""
        try:
            # Validasi IP
            if not self.validate_ip(ip_address):
                self.color.print_red(f"❌ Format IP tidak valid: {ip_address}")
                return None
            
            self.color.print_cyan(f"📡 Melacak IP: {ip_address}")
            
            # Request ke API
            response = requests.get(self.api_url + ip_address, timeout=self.timeout)
            
            if response.status_code == 200:
                data = response.json()
                
                if data.get("status") == "success":
                    return self.format_ip_info(data)
                else:
                    self.color.print_red(f"❌ Gagal: {data.get('message', 'Unknown error')}")
                    return None
            else:
                self.color.print_red(f"❌ Error HTTP: {response.status_code}")
                return None
                
        except requests.exceptions.Timeout:
            self.color.print_red("❌ Timeout: Server tidak merespon")
            return None
        except Exception as e:
            self.color.print_red(f"❌ Error: {e}")
            return None
    
    def format_ip_info(self, data):
        """Format info IP"""
        return {
            "ip": data.get("query", "N/A"),
            "negara": data.get("country", "N/A"),
            "kode_negara": data.get("countryCode", "N/A"),
            "region": data.get("regionName", "N/A"),
            "kota": data.get("city", "N/A"),
            "kode_pos": data.get("zip", "N/A"),
            "lat": data.get("lat", "N/A"),
            "lon": data.get("lon", "N/A"),
            "timezone": data.get("timezone", "N/A"),
            "isp": data.get("isp", "N/A"),
            "organisasi": data.get("org", "N/A"),
            "as": data.get("as", "N/A")
        }
    
    def display_ip_info(self, info):
        """Tampilkan info IP"""
        if not info:
            return
        
        print("\n" + self.color.red("="*60))
        print(self.color.red("📍 HASIL PELACAKAN IP"))
        print(self.color.red("="*60))
        
        fields = [
            ("IP Address", info['ip'], self.color.cyan),
            ("Negara", f"{info['negara']} ({info['kode_negara']})", self.color.green),
            ("Region", info['region'], self.color.yellow),
            ("Kota", info['kota'], self.color.yellow),
            ("Kode Pos", info['kode_pos'], self.color.white),
            ("Koordinat", f"{info['lat']}, {info['lon']}", self.color.magenta),
            ("Timezone", info['timezone'], self.color.blue),
            ("ISP", info['isp'], self.color.cyan),
            ("Organisasi", info['organisasi'], self.color.cyan),
            ("AS", info['as'], self.color.white)
        ]
        
        max_key_len = max(len(f[0]) for f in fields)
        
        for label, value, color_func in fields:
            if value and "N/A" not in value:
                padding = " " * (max_key_len - len(label))
                print(f"  {label}{padding} : {color_func(value)}")
        
        # Cek blacklist
        if self.config.is_enabled("blacklist"):
            self.check_blacklist_status(info['ip'])
        
        # Link Google Maps
        if info['lat'] != "N/A" and info['lon'] != "N/A":
            map_url = f"https://www.google.com/maps?q={info['lat']},{info['lon']}"
            print(f"\n🗺️  Google Maps: {self.color.green(map_url)}")
        
        print(self.color.red("="*60))
        print(self.color.yellow(f"🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"))
        print(self.color.red("="*60))
    
    def check_blacklist_status(self, ip):
        """Cek status blacklist"""
        if self.blacklist_db.check_ip(ip):
            print(f"\n⚠️  {self.color.red('IP TERDAFTAR DI BLACKLIST!')}")
        else:
            print(f"\n✅ {self.color.green('IP tidak terdaftar di blacklist')}")
    
    # ==================== WHOIS LOOKUP ====================
    def whois_lookup(self, target):
        """WHOIS lookup untuk IP atau domain"""
        if not self.config.is_enabled("whois"):
            self.color.print_yellow("⚠️  Fitur WHOIS dimatikan (aktifkan dengan: -config whois : on)")
            return
        
        try:
            self.color.print_cyan(f"🔍 WHOIS lookup untuk: {target}")
            
            # Coba gunakan whois library jika ada
            try:
                import whois
                w = whois.whois(target)
                
                print("\n" + self.color.red("="*60))
                print(self.color.red("📋 HASIL WHOIS LOOKUP"))
                print(self.color.red("="*60))
                
                # Tampilkan info penting
                important_fields = [
                    ("Domain Name", w.domain_name),
                    ("Registrar", w.registrar),
                    ("Creation Date", w.creation_date),
                    ("Expiration Date", w.expiration_date),
                    ("Updated Date", w.updated_date),
                    ("Name Servers", w.name_servers),
                    ("Status", w.status),
                    ("Registrant", w.registrant),
                    ("Admin Email", w.admin_email),
                    ("Tech Email", w.tech_email)
                ]
                
                for label, value in important_fields:
                    if value:
                        if isinstance(value, list):
                            value = ', '.join(str(v) for v in value[:3])
                            if len(w.name_servers) > 3:
                                value += f" dan {len(w.name_servers)-3} lainnya"
                        print(f"  {label}: {self.color.green(str(value))}")
                
                print(self.color.red("="*60))
                
            except ImportError:
                # Fallback ke command line whois
                self.whois_cli_fallback(target)
                
        except Exception as e:
            self.color.print_red(f"❌ Error WHOIS: {e}")
    
    def whois_cli_fallback(self, target):
        """Fallback menggunakan command line whois"""
        try:
            result = subprocess.run(['whois', target], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                print("\n" + self.color.cyan(result.stdout[:1000] + "..."))
            else:
                self.color.print_red("❌ Gagal mendapatkan WHOIS info")
        except:
            self.color.print_red("❌ WHOIS tidak tersedia (install whois package atau whois command)")
    
    # ==================== WEB TRACKING ====================
    def web_track(self, domain, ip_only=False):
        """Track domain untuk mendapatkan IP/hostname"""
        self.color.print_cyan(f"🌐 Web tracking untuk: {domain}")
        
        if not self.validate_domain(domain):
            self.color.print_red("❌ Format domain tidak valid")
            return None
        
        # Dapatkan IP dari domain
        ip = self.get_ip_from_domain(domain)
        
        if not ip:
            self.color.print_red("❌ Gagal mendapatkan IP dari domain")
            return None
        
        if ip_only:
            # Hanya tampilkan IP
            print(f"\n{self.color.green(ip)}")
            return ip
        
        # Tampilkan detail lengkap
        hostname = self.get_hostname_from_ip(ip)
        
        print("\n" + self.color.red("="*60))
        print(self.color.red("🌐 HASIL WEB TRACKING"))
        print(self.color.red("="*60))
        print(f"  Domain     : {self.color.cyan(domain)}")
        print(f"  IP Address : {self.color.green(ip)}")
        if hostname:
            print(f"  Hostname   : {self.color.yellow(hostname)}")
        
        # Track IP untuk detail lebih lanjut
        if not ip_only:
            info = self.track_ip(ip)
            if info:
                print(f"  Lokasi     : {self.color.magenta(info['kota'] + ', ' + info['negara'])}")
                print(f"  ISP        : {self.color.blue(info['isp'])}")
        
        print(self.color.red("="*60))
        
        return ip
    
    # ==================== PING TEST ====================
    def ping_test(self, target, count=None):
        """Test ping ke target"""
        if not self.config.is_enabled("ping"):
            self.color.print_yellow("⚠️  Fitur PING dimatikan (aktifkan dengan: -config ping : on)")
            return
        
        if not count:
            count = self.config.get("default_ping_count", 4)
        
        self.color.print_cyan(f"📡 Ping test ke {target} ({count}x)")
        
        # Tentukan parameter ping berdasarkan OS
        param = '-n' if platform.system().lower() == 'windows' else '-c'
        
        try:
            # Build command
            command = ['ping', param, str(count), target]
            
            # Run ping
            result = subprocess.run(command, capture_output=True, text=True, timeout=30)
            
            print("\n" + self.color.red("="*60))
            print(self.color.red("📊 HASIL PING TEST"))
            print(self.color.red("="*60))
            
            # Parse dan tampilkan hasil
            output = result.stdout
            
            # Cari statistik
            if platform.system().lower() == 'windows':
                # Windows format
                stats = re.findall(r'Minimum = (\d+)ms, Maximum = (\d+)ms, Average = (\d+)ms', output)
                if stats:
                    min_ms, max_ms, avg_ms = stats[0]
                    print(f"  Minimum : {self.color.green(min_ms)} ms")
                    print(f"  Maximum : {self.color.yellow(max_ms)} ms")
                    print(f"  Rata-rata : {self.color.cyan(avg_ms)} ms")
                
                # Packet loss
                loss = re.findall(r'Lost = (\d+) \((\d+)% loss\)', output)
                if loss:
                    lost, percent = loss[0]
                    color = self.color.green if percent == '0' else self.color.red
                    print(f"  Packet Loss : {color(percent + '%')} ({lost} paket hilang)")
            else:
                # Linux/Unix format
                stats = re.findall(r'(\d+) packets transmitted, (\d+) received, (\d+)% packet loss', output)
                if stats:
                    transmitted, received, loss = stats[0]
                    color = self.color.green if loss == '0' else self.color.red
                    print(f"  Packet Loss : {color(loss + '%')} ({received}/{transmitted} received)")
                
                # RTT stats
                rtt = re.findall(r'rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms', output)
                if rtt:
                    min_rtt, avg_rtt, max_rtt, mdev = rtt[0]
                    print(f"  Minimum : {self.color.green(min_rtt)} ms")
                    print(f"  Rata-rata : {self.color.cyan(avg_rtt)} ms")
                    print(f"  Maximum : {self.color.yellow(max_rtt)} ms")
            
            # Tampilkan output mentah jika diminta
            if '-v' in sys.argv:
                print("\n" + self.color.cyan("Detail:"))
                print(output)
            
            print(self.color.red("="*60))
            
        except subprocess.TimeoutExpired:
            self.color.print_red("❌ Timeout ping")
        except Exception as e:
            self.color.print_red(f"❌ Error ping: {e}")
    
    # ==================== BULK SCAN ====================
    def bulk_scan(self, filepath, check_blacklist=False):
        """Scan banyak IP dari file"""
        try:
            if not os.path.exists(filepath):
                self.color.print_red(f"❌ File tidak ditemukan: {filepath}")
                return
            
            self.color.print_cyan(f"📂 Membaca file: {filepath}")
            
            with open(filepath, 'r') as f:
                lines = f.readlines()
            
            results = []
            blacklisted = []
            
            print("\n" + self.color.red("="*60))
            print(self.color.red(f"📋 BULK SCAN ({len(lines)} target)"))
            print(self.color.red("="*60))
            
            for i, line in enumerate(lines, 1):
                target = line.strip()
                if not target or target.startswith('#'):
                    continue
                
                print(f"\n{self.color.yellow(f'[{i}] Scanning: {target}')}")
                
                # Cek apakah IP atau domain
                if self.validate_ip(target):
                    # Ini IP
                    info = self.track_ip(target)
                    if info:
                        results.append(info)
                        
                        if check_blacklist:
                            if self.blacklist_db.check_ip(target):
                                blacklisted.append(target)
                                print(self.color.red(f"  ⚠️  TERBLACKLIST!"))
                
                elif self.validate_domain(target):
                    # Ini domain
                    ip = self.web_track(target, ip_only=True)
                    if ip:
                        if check_blacklist and self.blacklist_db.check_ip(ip):
                            blacklisted.append(ip)
                            print(self.color.red(f"  ⚠️  IP TERBLACKLIST!"))
                else:
                    print(self.color.red(f"  ❌ Format tidak valid"))
            
            # Summary
            print("\n" + self.color.red("="*60))
            print(self.color.red("📊 SUMMARY"))
            print(self.color.red("="*60))
            print(f"  Total target : {len(lines)}")
            print(f"  Berhasil     : {self.color.green(str(len(results)))}")
            print(f"  Gagal        : {self.color.red(str(len(lines)-len(results)))}")
            
            if check_blacklist:
                print(f"  Terblacklist : {self.color.red(str(len(blacklisted)))}")
                if blacklisted:
                    print(f"\n  {self.color.red('Daftar IP Terblacklist:')}")
                    for ip in blacklisted:
                        print(f"    • {self.color.red(ip)}")
            
            print(self.color.red("="*60))
            
            # Simpan hasil
            if results:
                filename = f"bulk_scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(filename, 'w') as f:
                    json.dump(results, f, indent=2)
                print(self.color.green(f"\n✅ Hasil disimpan ke: {filename}"))
            
        except Exception as e:
            self.color.print_red(f"❌ Error bulk scan: {e}")
    
    # ==================== CONFIG COMMANDS ====================
    def handle_config(self, args):
        """Handle perintah konfigurasi"""
        if len(args) < 3:
            # Tampilkan config saat ini
            print("\n" + self.color.red("="*60))
            print(self.color.red("⚙️  KONFIGURASI SAAT INI"))
            print(self.color.red("="*60))
            for key, value in self.config.config.items():
                status = self.color.green(value) if value == "on" else self.color.red(value)
                print(f"  {key:15} : {status}")
            print(self.color.red("="*60))
            print("\nCara ubah: -config <feature> : <on/off>")
            print("Contoh: -config whois : off")
            return
        
        try:
            # Parse "feature : value"
            config_str = ' '.join(args[2:])
            if ':' in config_str:
                feature, value = config_str.split(':', 1)
                feature = feature.strip().lower()
                value = value.strip().lower()
                
                if value in ['on', 'off']:
                    if self.config.set(feature, value):
                        self.color.print_green(f"✅ Config {feature} diubah ke {value}")
                        
                        # Update color manager jika colorama diubah
                        if feature == "colorama":
                            self.color.colorama_enabled = (value == "on") and COLORAMA_AVAILABLE
                    else:
                        self.color.print_red("❌ Gagal menyimpan config")
                else:
                    self.color.print_red("❌ Nilai harus 'on' atau 'off'")
            else:
                self.color.print_red("❌ Format salah. Gunakan: -config feature : on/off")
                
        except Exception as e:
            self.color.print_red(f"❌ Error: {e}")
    
    # ==================== BLACKLIST COMMANDS ====================
    def handle_blacklist(self, args):
        """Handle perintah blacklist"""
        if len(args) < 3:
            # Tampilkan daftar blacklist
            blacklist = self.blacklist_db.get_all()
            print("\n" + self.color.red("="*60))
            print(self.color.red("📋 BLACKLIST DATABASE"))
            print(self.color.red("="*60))
            print(f"  Total IP: {self.color.yellow(str(len(blacklist)))}")
            if blacklist:
                print("\n  Daftar IP:")
                for ip in blacklist[:20]:  # Tampilkan max 20
                    print(f"    • {self.color.red(ip)}")
                if len(blacklist) > 20:
                    print(f"    ... dan {len(blacklist)-20} lainnya")
            print(self.color.red("="*60))
            return
        
        cmd = args[2].lower()
        
        if cmd == "add" and len(args) >= 4:
            # Add IP ke blacklist
            ip = args[3]
            if self.blacklist_db.add_ip(ip):
                self.color.print_green(f"✅ IP {ip} ditambahkan ke blacklist")
            else:
                self.color.print_red(f"❌ Gagal menambahkan {ip} (format tidak valid)")
        
        elif cmd == "remove" and len(args) >= 4:
            # Remove IP dari blacklist
            ip = args[3]
            if self.blacklist_db.remove_ip(ip):
                self.color.print_green(f"✅ IP {ip} dihapus dari blacklist")
            else:
                self.color.print_red(f"❌ IP {ip} tidak ditemukan di blacklist")
        
        elif cmd == "import" and len(args) >= 4:
            # Import dari file
            filename = args[3]
            count = self.blacklist_db.add_from_file(filename)
            self.color.print_green(f"✅ Diimpor {count} IP ke blacklist")
        
        elif cmd == "check" and len(args) >= 4:
            # Check IP
            ip = args[3]
            if self.blacklist_db.check_ip(ip):
                self.color.print_red(f"⚠️  IP {ip} TERDAFTAR di blacklist")
            else:
                self.color.print_green(f"✅ IP {ip} TIDAK terdaftar di blacklist")
        
        else:
            self.color.print_red("❌ Perintah tidak dikenal")
            print("\nPerintah blacklist:")
            print("  -add <ip>        : Tambah IP ke blacklist")
            print("  -remove <ip>     : Hapus IP dari blacklist")
            print("  -import <file>   : Import IP dari file")
            print("  -check <ip>      : Cek IP di blacklist")
            print("  (tanpa argumen)  : Lihat daftar blacklist")

# ==================== MAIN FUNCTION ====================
def main():
    # Clear screen
    os.system('cls' if os.name == 'nt' else 'clear')
    
    # Tampilkan ASCII ART
    print(Fore.RED + ASCII_ART + Style.RESET_ALL if COLORAMA_AVAILABLE else ASCII_ART)
    print(Fore.YELLOW + "developed by : alzzdevmaret" + Style.RESET_ALL if COLORAMA_AVAILABLE else "developed by : alzzdevmaret")
    print()
    
    # Inisialisasi tracker
    tracker = IPTrackerPro()
    
    # Parse arguments
    if len(sys.argv) < 2:
        show_help()
        return
    
    cmd = sys.argv[1]
    
    # ==================== COMMAND HANDLER ====================
    
    # HELP
    if cmd in ['-h', '--help', 'help']:
        show_help()
    
    # CONFIG
    elif cmd == '-config':
        tracker.handle_config(sys.argv)
    
    # ADD BLACKLIST
    elif cmd == '-add' and len(sys.argv) >= 3:
        if sys.argv[2].endswith('.txt'):
            tracker.blacklist_db.add_from_file(sys.argv[2])
        else:
            tracker.handle_blacklist(['', '-add'] + sys.argv[2:])
    
    # BLACKLIST COMMANDS
    elif cmd == '-blacklist':
        tracker.handle_blacklist(sys.argv)
    
    # WEBTRACK
    elif cmd == '-webtrack' and len(sys.argv) >= 3:
        domain = sys.argv[2]
        ip_only = '-ip-o' in sys.argv
        tracker.web_track(domain, ip_only)
    
    # TRACK IP
    elif cmd == '-track':
        if len(sys.argv) < 3:
            tracker.color.print_red("❌ Masukkan IP atau 'path=(file)'")
            return
        
        target = sys.argv[2]
        
        # Cek apakah bulk scan dari file
        if target.startswith('path='):
            filepath = target[5:]  # Ambil setelah 'path='
            check_blacklist = '-blacklist' in sys.argv
            tracker.bulk_scan(filepath, check_blacklist)
        
        # Single IP track
        else:
            # Track IP
            if target.lower() == 'myip':
                # Dapatkan IP sendiri
                try:
                    response = requests.get("https://api.ipify.org?format=json", timeout=5)
                    if response.status_code == 200:
                        target = response.json()["ip"]
                        tracker.color.print_green(f"✅ IP Anda: {target}")
                except:
                    tracker.color.print_red("❌ Gagal mendapatkan IP sendiri")
                    return
            
            info = tracker.track_ip(target)
            if info:
                tracker.display_ip_info(info)
                
                # WHOIS jika diminta
                if '-whois' in sys.argv:
                    tracker.whois_lookup(target)
                
                # PING jika diminta
                if '-ping' in sys.argv:
                    count = None
                    if '-c' in sys.argv:
                        try:
                            c_index = sys.argv.index('-c')
                            if c_index + 1 < len(sys.argv):
                                count = int(sys.argv[c_index + 1])
                        except:
                            pass
                    tracker.ping_test(target, count)
    
    else:
        tracker.color.print_red(f"❌ Perintah tidak dikenal: {cmd}")
        show_help()

def show_help():
    """Tampilkan help"""
    help_text = f"""
{Fore.RED if COLORAMA_AVAILABLE else ''}╔══════════════════════════════════════════════════════════╗
║                 IP TRACKER PRO - HELP                     ║
╚══════════════════════════════════════════════════════════╝{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}

{Fore.CYAN if COLORAMA_AVAILABLE else ''}📌 BASIC COMMANDS:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  main.py -track myip                          # Lacak IP sendiri
  main.py -track 8.8.8.8                       # Lacak IP tertentu
  main.py -track 8.8.8.8 -whois                 # Track + WHOIS
  main.py -track 8.8.8.8 -ping                  # Track + Ping
  main.py -track 8.8.8.8 -ping -c 10            # Ping 10 kali

{Fore.CYAN if COLORAMA_AVAILABLE else ''}🌐 WEB TRACKING:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  main.py -webtrack google.com                  # Track domain
  main.py -webtrack google.com -ip-o            # Hanya tampilkan IP

{Fore.CYAN if COLORAMA_AVAILABLE else ''}⚙️  CONFIGURATION:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  main.py -config                               # Lihat config
  main.py -config whois : off                    # Matikan WHOIS
  main.py -config colorama : off                 # Matikan warna

{Fore.CYAN if COLORAMA_AVAILABLE else ''}📋 BLACKLIST DATABASE:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  main.py -add 192.168.1.100                     # Tambah IP ke blacklist
  main.py -add blacklist_ips.txt                  # Import dari file
  main.py -blacklist                             # Lihat daftar blacklist
  main.py -blacklist check 8.8.8.8                # Cek IP di blacklist
  main.py -blacklist remove 192.168.1.100         # Hapus dari blacklist

{Fore.CYAN if COLORAMA_AVAILABLE else ''}📂 BULK SCAN:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  main.py -track path=daftar_ip.txt               # Scan semua IP di file
  main.py -track path=daftar_ip.txt -blacklist    # Scan + cek blacklist

{Fore.YELLOW if COLORAMA_AVAILABLE else ''}📌 Contoh file daftar_ip.txt:{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}
  # Ini komentar
  8.8.8.8
  google.com
  1.1.1.1
  myip
"""
    print(help_text)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW if COLORAMA_AVAILABLE else ''}⚠️  Program dihentikan{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}")
        sys.exit(0)
    except Exception as e:
        print(f"{Fore.RED if COLORAMA_AVAILABLE else ''}❌ Error: {e}{Style.RESET_ALL if COLORAMA_AVAILABLE else ''}")
        sys.exit(1)
