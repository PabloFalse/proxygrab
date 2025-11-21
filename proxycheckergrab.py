#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import threading
import time
import os
import sys
import random
import json
import signal
from bs4 import BeautifulSoup
from colorama import Fore, Style, init
import concurrent.futures

# Инициализация colorama
init(autoreset=True)

class HogoProxyGrabber:
    def __init__(self):
        self.proxies = []
        self.working_proxies = []
        self.custom_proxies = []
        self.username = "Hogo"
        
        # Настройки Telegram
        self.telegram_config = {
            'bot_token': '',
            'chat_id': '',
            'enabled': False
        }
        
        # Настройки таймера
        self.timer_config = {
            'enabled': False,
            'minutes': 5,
            'start_time': 0
        }
        
        # Флаг для остановки проверки
        self.stop_checking = False
        
        # Загружаем конфигурацию
        self.load_config()
        
        # МЕГА список источников
        self.sources = [
            "https://www.sslproxies.org/",
            "https://free-proxy-list.net/",
            "https://us-proxy.org/",
            "https://www.proxy-list.download/HTTP",
            "https://www.socks-proxy.net/",
            "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks4",
            "https://api.proxyscrape.com/v2/?request=getproxies&protocol=socks5",
            "https://api.proxyscrape.com/v2/?request=getproxies&protocol=all",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
            "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
            "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/http.txt",
            "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks4.txt",
            "https://raw.githubusercontent.com/ShiftyTR/Proxy-List/master/socks5.txt",
        ]
        
        random.shuffle(self.sources)
        
        # Статистика
        self.stats = {
            'total_found': 0,
            'working': 0,
            'failed': 0,
            'checked': 0,
            'check_time': 0,
            'sources_worked': 0,
            'sources_failed': 0,
            'by_type': {'http': 0, 'https': 0, 'socks4': 0, 'socks5': 0},
            'custom_working': 0
        }
        
        self.load_custom_proxies()
        
        # Обработчик сигнала для graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)

    # ==================== TELEGRAM METHODS ====================

    def save_split_proxy_files(self):
        """Сохраняет прокси в отдельные файлы по типам"""
        if not self.working_proxies:
            return False, "Нет рабочих прокси для сохранения"
        
        try:
            # Группируем прокси по типам
            by_type = {'http': [], 'socks4': [], 'socks5': []}
            for proxy in self.working_proxies:
                ptype = proxy['type']
                if ptype in ['http', 'https']:
                    by_type['http'].append(proxy)
                elif ptype in by_type:
                    by_type[ptype].append(proxy)
            
            # Сохраняем в отдельные файлы
            files_created = []
            
            # HTTP/HTTPS прокси
            if by_type['http']:
                http_filename = f"http_proxies_{int(time.time())}.txt"
                with open(http_filename, 'w', encoding="utf-8") as f:
                    f.write(f"# HTTP/HTTPS Прокси - Hogo Proxy Grabber\n")
                    f.write(f"# Собрано: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"# Всего: {len(by_type['http'])} прокси\n")
                    f.write(f"# Средняя скорость: {sum(p['response_time'] for p in by_type['http']) / len(by_type['http']):.0f}ms\n\n")
                    
                    for proxy in sorted(by_type['http'], key=lambda x: x['response_time']):
                        source_mark = " # 👑" if proxy.get('source') == 'custom' else ""
                        f.write(f"{proxy['address']} | {proxy['response_time']}ms{source_mark}\n")
                
                files_created.append(('🌐 HTTP', http_filename, len(by_type['http'])))
            
            # SOCKS4 прокси
            if by_type['socks4']:
                socks4_filename = f"socks4_proxies_{int(time.time())}.txt"
                with open(socks4_filename, 'w', encoding="utf-8") as f:
                    f.write(f"# SOCKS4 Прокси - Hogo Proxy Grabber\n")
                    f.write(f"# Собрано: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"# Всего: {len(by_type['socks4'])} прокси\n")
                    f.write(f"# Средняя скорость: {sum(p['response_time'] for p in by_type['socks4']) / len(by_type['socks4']):.0f}ms\n\n")
                    
                    for proxy in sorted(by_type['socks4'], key=lambda x: x['response_time']):
                        source_mark = " # 👑" if proxy.get('source') == 'custom' else ""
                        f.write(f"{proxy['address']} | {proxy['response_time']}ms{source_mark}\n")
                
                files_created.append(('🔒 SOCKS4', socks4_filename, len(by_type['socks4'])))
            
            # SOCKS5 прокси
            if by_type['socks5']:
                socks5_filename = f"socks5_proxies_{int(time.time())}.txt"
                with open(socks5_filename, 'w', encoding="utf-8") as f:
                    f.write(f"# SOCKS5 Прокси - Hogo Proxy Grabber\n")
                    f.write(f"# Собрано: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"# Всего: {len(by_type['socks5'])} прокси\n")
                    f.write(f"# Средняя скорость: {sum(p['response_time'] for p in by_type['socks5']) / len(by_type['socks5']):.0f}ms\n\n")
                    
                    for proxy in sorted(by_type['socks5'], key=lambda x: x['response_time']):
                        source_mark = " # 👑" if proxy.get('source') == 'custom' else ""
                        f.write(f"{proxy['address']} | {proxy['response_time']}ms{source_mark}\n")
                
                files_created.append(('⚡ SOCKS5', socks5_filename, len(by_type['socks5'])))
            
            return True, files_created
            
        except Exception as e:
            return False, f"Ошибка создания файлов: {str(e)}"

    def send_split_proxies_to_telegram(self):
        """Отправляет разделенные файлы прокси в Telegram"""
        if not self.working_proxies:
            return False, "❌ Нет рабочих прокси для отправки"
        
        print(f"{Fore.CYAN}📁 Создание разделенных файлов...{Style.RESET_ALL}")
        
        # Создаем разделенные файлы
        success, result = self.save_split_proxy_files()
        if not success:
            return False, result
        
        files_created = result
        total_sent = 0
        
        print(f"{Fore.GREEN}✅ Создано {len(files_created)} файлов{Style.RESET_ALL}")
        
        # Создаем основное сообщение со статистикой
        main_message = (
            f"🚀 <b>HOGO Proxy Grabber - РАЗДЕЛЕННЫЕ ПРОКСИ</b>\n"
            f"👑 <b>Пользователь:</b> {self.username}\n"
            f"📅 <b>Дата:</b> {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"⏱ <b>Время сбора:</b> {self.stats['check_time']}сек\n"
            f"📊 <b>Проверено:</b> {self.stats['checked']} из {self.stats['total_found']}\n"
            f"🔧 <b>Источники:</b> {self.stats['sources_worked']}/{len(self.sources)}\n"
        )
        
        # Добавляем статистику по типам
        for file_type, filename, count in files_created:
            icon = file_type.split(' ')[0]
            main_message += f"{icon} <b>{file_type.split(' ')[1]}:</b> {count} прокси\n"
        
        if self.stats['custom_working'] > 0:
            main_message += f"👑 <b>Ваших прокси:</b> {self.stats['custom_working']}\n"
        
        main_message += f"\n📎 <b>Прикреплено файлов:</b> {len(files_created)}"
        
        try:
            # Отправляем основное сообщение
            print(f"{Fore.CYAN}📨 Отправка основного сообщения...{Style.RESET_ALL}")
            success, message = self.send_to_telegram(main_message)
            if not success:
                print(f"{Fore.RED}{message}{Style.RESET_ALL}")
            
            # Отправляем каждый файл отдельно
            for file_type, filename, count in files_created:
                print(f"{Fore.CYAN}📤 Отправка {file_type}...{Style.RESET_ALL}")
                
                file_caption = (
                    f"{file_type} Прокси\n"
                    f"👑 Пользователь: {self.username}\n"
                    f"📅 Дата: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    f"📊 Количество: {count} прокси\n"
                    f"⚡ Отсортированы по скорости"
                )
                
                success, message = self.send_to_telegram(file_caption, filename)
                if success:
                    print(f"{Fore.GREEN}✅ {file_type} отправлен ({count} прокси){Style.RESET_ALL}")
                    total_sent += 1
                    
                    # Удаляем временный файл после отправки
                    try:
                        os.remove(filename)
                    except:
                        pass
                else:
                    print(f"{Fore.RED}❌ Ошибка отправки {file_type}: {message}{Style.RESET_ALL}")
            
            # Удаляем все временные файлы (на случай если какие-то не удалились)
            self.cleanup_temp_files()
            
            if total_sent > 0:
                return True, f"✅ Успешно отправлено {total_sent} файлов с прокси в Telegram!"
            else:
                return False, "❌ Не удалось отправить ни одного файла"
                
        except Exception as e:
            # Убираем временные файлы при ошибке
            self.cleanup_temp_files()
            return False, f"❌ Ошибка отправки: {str(e)}"

    def cleanup_temp_files(self):
        """Очищает временные файлы прокси"""
        try:
            current_time = int(time.time())
            # Удаляем файлы созданные за последние 10 минут
            for filename in os.listdir('.'):
                if (filename.startswith('http_proxies_') or 
                    filename.startswith('socks4_proxies_') or 
                    filename.startswith('socks5_proxies_')) and filename.endswith('.txt'):
                    try:
                        file_time = int(filename.split('_')[-1].split('.')[0])
                        if current_time - file_time > 600:  # 10 минут
                            os.remove(filename)
                    except:
                        os.remove(filename)
        except:
            pass

    def send_proxies_menu(self):
        """Меню отправки прокси в Telegram с выбором формата"""
        if not self.working_proxies:
            print(f"{Fore.RED}❌ Нет рабочих прокси для отправки!{Style.RESET_ALL}")
            input(f"\n{Fore.YELLOW}⏎ Нажмите Enter...")
            return
        
        while True:
            os.system('clear')
            print(f"{Fore.CYAN}╔════════════════ ОТПРАВКА В TELEGRAM ═══════════╗")
            print(f"║ {Fore.YELLOW}Всего рабочих прокси: {len(self.working_proxies)}{Fore.CYAN}           ║")
            print(f"║ {Fore.GREEN}HTTP: {self.stats['by_type']['http']}{Fore.CYAN} | {Fore.GREEN}SOCKS4: {self.stats['by_type']['socks4']}{Fore.CYAN} | {Fore.MAGENTA}SOCKS5: {self.stats['by_type']['socks5']}{Fore.CYAN} ║")
            print(f"║                                              ║")
            print(f"║ {Fore.YELLOW}1{Fore.CYAN}. Отправить ОДНИМ файлом (все типы)       ║")
            print(f"║ {Fore.YELLOW}2{Fore.CYAN}. Отправить ТРЕМЯ файлами (раздельно)     ║")
            print(f"║ {Fore.YELLOW}3{Fore.CYAN}. Назад                                  ║")
            print(f"╚══════════════════════════════════════════╝{Style.RESET_ALL}")
            
            choice = input(f"\n{Fore.GREEN}👉 Выберите формат отправки: {Style.RESET_ALL}")
            
            if choice == '1':
                self.send_single_file_to_telegram()
                break
                
            elif choice == '2':
                self.send_split_files_to_telegram()
                break
                
            elif choice == '3':
                break
            else:
                print(f"{Fore.RED}❌ Неверный выбор!{Style.RESET_ALL}")
                time.sleep(1)

    def send_single_file_to_telegram(self):
        """Отправляет один файл со всеми прокси"""
        print(f"\n{Fore.CYAN}📤 Отправка одного файла со всеми прокси...{Style.RESET_ALL}")
        
        # Сначала сохраняем в общий файл
        count = self.save_working_proxies()
        if count == 0:
            return
        
        success, message = self.send_proxies_to_telegram()
        
        if success:
            print(f"{Fore.GREEN}{message}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}{message}{Style.RESET_ALL}")
        
        input(f"\n{Fore.YELLOW}⏎ Нажмите Enter...")

    def send_split_files_to_telegram(self):
        """Отправляет разделенные файлы прокси"""
        print(f"\n{Fore.CYAN}📁 Отправка разделенных файлов прокси...{Style.RESET_ALL}")
        
        success, message = self.send_split_proxies_to_telegram()
        
        if success:
            print(f"{Fore.GREEN}{message}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}{message}{Style.RESET_ALL}")
        
        input(f"\n{Fore.YELLOW}⏎ Нажмите Enter...")

    def send_proxies_to_telegram(self, filename="working_proxies.txt"):
        """Отправляет файл с прокси в Telegram (старый метод для обратной совместимости)"""
        if not os.path.exists(filename):
            return False, f"❌ Файл {filename} не найден"
        
        try:
            # Читаем файл для создания описания
            with open(filename, "r", encoding="utf-8") as f:
                lines = f.readlines()
            
            total_proxies = 0
            http_count = 0
            socks4_count = 0
            socks5_count = 0
            
            for line in lines:
                if '|' in line and not line.startswith('#'):
                    total_proxies += 1
                    if 'socks4' in line:
                        socks4_count += 1
                    elif 'socks5' in line:
                        socks5_count += 1
                    else:
                        http_count += 1
            
            # Создаем описание
            caption = (
                f"🚀 <b>HOGO Proxy Grabber - ВСЕ ПРОКСИ</b>\n"
                f"👑 <b>Пользователь:</b> {self.username}\n"
                f"📅 <b>Дата:</b> {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"📊 <b>Всего прокси:</b> {total_proxies}\n"
                f"🌐 <b>HTTP:</b> {http_count} | 🔒 <b>SOCKS4:</b> {socks4_count} | ⚡ <b>SOCKS5:</b> {socks5_count}\n"
                f"⏱ <b>Время сбора:</b> {self.stats['check_time']}сек\n"
                f"📋 <b>Формат:</b> Все типы в одном файле"
            )
            
            success, message = self.send_to_telegram(caption, filename)
            return success, message
            
        except Exception as e:
            return False, f"❌ Ошибка подготовки файла: {str(e)}"

    def send_to_telegram(self, message, filename=None):
        """Отправляет сообщение или файл в Telegram"""
        if not self.telegram_config['enabled']:
            return False, "Telegram отключен"
        
        if not self.telegram_config['bot_token'] or not self.telegram_config['chat_id']:
            return False, "Токен бота или Chat ID не настроены"
        
        try:
            if filename and os.path.exists(filename):
                # Отправка файла
                url = f"https://api.telegram.org/bot{self.telegram_config['bot_token']}/sendDocument"
                files = {'document': open(filename, 'rb')}
                data = {'chat_id': self.telegram_config['chat_id'], 'caption': message, 'parse_mode': 'HTML'}
                
                response = requests.post(url, files=files, data=data, timeout=30)
                files['document'].close()
                
                if response.status_code == 200:
                    return True, "✅ Файл отправлен в Telegram!"
                else:
                    error_info = response.json()
                    return False, f"❌ Ошибка отправки файла: {error_info.get('description', 'Unknown error')}"
            else:
                # Отправка текстового сообщения
                url = f"https://api.telegram.org/bot{self.telegram_config['bot_token']}/sendMessage"
                data = {
                    'chat_id': self.telegram_config['chat_id'],
                    'text': message,
                    'parse_mode': 'HTML'
                }
                
                response = requests.post(url, data=data, timeout=10)
                
                if response.status_code == 200:
                    return True, "✅ Сообщение отправлено в Telegram!"
                else:
                    error_info = response.json()
                    return False, f"❌ Ошибка отправки: {error_info.get('description', 'Unknown error')}"
                
        except Exception as e:
            return False, f"❌ Ошибка отправки: {str(e)}"

    # ==================== OTHER ESSENTIAL METHODS ====================

    def signal_handler(self, signum, frame):
        """Обработчик сигнала Ctrl+C"""
        print(f"\n{Fore.YELLOW}🛑 Получен сигнал остановки...{Style.RESET_ALL}")
        self.stop_checking = True
    
    def load_config(self):
        """Загружает конфигурацию"""
        try:
            if os.path.exists("telegram_config.json"):
                with open("telegram_config.json", "r", encoding="utf-8") as f:
                    loaded_config = json.load(f)
                    # Обновляем только существующие ключи
                    for key in self.telegram_config:
                        if key in loaded_config:
                            self.telegram_config[key] = loaded_config[key]
                print(f"{Fore.GREEN}✅ Конфигурация Telegram загружена{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.YELLOW}⚠️ Ошибка загрузки конфигурации: {e}{Style.RESET_ALL}")
    
    def save_config(self):
        """Сохраняет конфигурацию"""
        try:
            with open("telegram_config.json", "w", encoding="utf-8") as f:
                json.dump(self.telegram_config, f, indent=4, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"{Fore.RED}❌ Ошибка сохранения конфигурации: {e}{Style.RESET_ALL}")
            return False

    def load_custom_proxies(self):
        """Загружает пользовательские прокси из файла"""
        try:
            if os.path.exists("custom_proxies.txt"):
                with open("custom_proxies.txt", "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            if "|" in line:
                                parts = line.split("|")
                                proxy_addr = parts[0].strip()
                                proxy_type = parts[1].strip().lower()
                            else:
                                proxy_addr = line
                                proxy_type = "http"
                            
                            if ":" in proxy_addr:
                                self.custom_proxies.append({
                                    'address': proxy_addr,
                                    'type': proxy_type,
                                    'source': 'custom'
                                })
                
                print(f"{Fore.GREEN}✅ Загружено {len(self.custom_proxies)} пользовательских прокси{Style.RESET_ALL}")
        except Exception as e:
            print(f"{Fore.RED}❌ Ошибка загрузки пользовательских прокси: {e}{Style.RESET_ALL}")

    def save_working_proxies(self, filename="working_proxies.txt"):
        """Сохраняет рабочие прокси в файл"""
        if not self.working_proxies:
            print(f"{Fore.RED}❌ Нет рабочих прокси для сохранения!{Style.RESET_ALL}")
            return 0
        
        try:
            with open(filename, 'w', encoding="utf-8") as f:
                f.write(f"# MEGA PROXY LIST - Создано для {self.username}\n")
                f.write(f"# Собрано: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"# Всего прокси: {len(self.working_proxies)} из {self.stats['total_found']}\n")
                f.write(f"# Проверено: {self.stats['checked']} из {self.stats['total_found']}\n")
                f.write(f"# Время проверки: {self.stats['check_time']}сек\n")
                f.write(f"# Источники: {self.stats['sources_worked']}/{len(self.sources)}\n")
                if self.stats['custom_working'] > 0:
                    f.write(f"# Пользовательских прокси {self.username}: {self.stats['custom_working']}\n")
                f.write(f"# HTTP: {self.stats['by_type']['http']} | HTTPS: {self.stats['by_type']['https']} | SOCKS4: {self.stats['by_type']['socks4']} | SOCKS5: {self.stats['by_type']['socks5']}\n\n")
                
                by_type = {'http': [], 'https': [], 'socks4': [], 'socks5': []}
                for proxy in self.working_proxies:
                    by_type[proxy['type']].append(proxy)
                
                for ptype in ['http', 'https', 'socks4', 'socks5']:
                    if by_type[ptype]:
                        f.write(f"\n# {ptype.upper()} ПРОКСИ ({len(by_type[ptype])} шт)\n")
                        for proxy_info in by_type[ptype]:
                            source_mark = " # 👑" if proxy_info.get('source') == 'custom' else ""
                            f.write(f"{proxy_info['address']} | {proxy_info['type']} | {proxy_info['response_time']}ms{source_mark}\n")
            
            print(f"{Fore.GREEN}💾 Сохранено {len(self.working_proxies)} рабочих прокси в {filename}{Style.RESET_ALL}")
            return len(self.working_proxies)
            
        except Exception as e:
            print(f"{Fore.RED}❌ Ошибка при сохранении: {e}{Style.RESET_ALL}")
            return 0

    # ==================== TELEGRAM MENU ====================

    def telegram_menu(self):
        """Меню управления Telegram"""
        while True:
            os.system('clear')
            self.print_telegram_header()
            
            choice = input(f"\n{Fore.GREEN}👉 Выберите действие: {Style.RESET_ALL}")
            
            if choice == '1':
                self.configure_bot_token()
                
            elif choice == '2':
                self.configure_chat_id()
                
            elif choice == '3':
                self.test_telegram_connection_menu()
                
            elif choice == '4':
                self.toggle_telegram()
                
            elif choice == '5':
                self.send_test_message()
                
            elif choice == '6':
                if self.working_proxies:
                    self.send_proxies_menu()
                else:
                    print(f"{Fore.RED}❌ Нет рабочих прокси для отправки!{Style.RESET_ALL}")
                    input(f"\n{Fore.YELLOW}⏎ Нажмите Enter...")
                
            elif choice == '7':
                self.show_telegram_guide()
                
            elif choice == '8':
                break
            else:
                print(f"{Fore.RED}❌ Неверный выбор!{Style.RESET_ALL}")
                time.sleep(1)

    def print_telegram_header(self):
        """Печатает заголовок меню Telegram с текущими настройками"""
        telegram_status = "✅ ВКЛЮЧЕН" if self.telegram_config['enabled'] else "❌ ВЫКЛЮЧЕН"
        
        # Форматируем отображение токена и chat_id
        bot_token_display = self.telegram_config['bot_token']
        if bot_token_display:
            if len(bot_token_display) > 20:
                bot_token_display = bot_token_display[:17] + "..."
        else:
            bot_token_display = "Не установлен"
            
        chat_id_display = self.telegram_config['chat_id']
        if chat_id_display:
            if len(chat_id_display) > 20:
                chat_id_display = chat_id_display[:17] + "..."
        else:
            chat_id_display = "Не установлен"
        
        print(f"{Fore.CYAN}╔════════════════ TELEGRAM МЕНЮ ═══════════╗")
        print(f"║ {Fore.YELLOW}Статус: {telegram_status:<30} {Fore.CYAN}║")
        print(f"║ {Fore.YELLOW}Токен бота: {bot_token_display:<24} {Fore.CYAN}║")
        print(f"║ {Fore.YELLOW}Chat ID: {chat_id_display:<28} {Fore.CYAN}║")
        print(f"║                                              ║")
        print(f"║ {Fore.YELLOW}1{Fore.CYAN}. Установить токен бота               ║")
        print(f"║ {Fore.YELLOW}2{Fore.CYAN}. Установить Chat ID                 ║")
        print(f"║ {Fore.YELLOW}3{Fore.CYAN}. Проверить соединение               ║")
        print(f"║ {Fore.YELLOW}4{Fore.CYAN}. Включить/выключить отправку        ║")
        print(f"║ {Fore.YELLOW}5{Fore.CYAN}. Отправить тестовое сообщение       ║")
        print(f"║ {Fore.YELLOW}6{Fore.CYAN}. Отправить прокси в Telegram        ║")
        print(f"║ {Fore.YELLOW}7{Fore.CYAN}. Инструкция по настройке            ║")
        print(f"║ {Fore.YELLOW}8{Fore.CYAN}. Назад                              ║")
        print(f"╚══════════════════════════════════════════╝{Style.RESET_ALL}")

    # ... (остальные методы configure_bot_token, configure_chat_id, test_telegram_connection и т.д.)
    # Они остаются без изменений из предыдущей версии

    def ask_send_to_telegram(self):
        """Спрашивает пользователя, отправить ли прокси в Telegram"""
        if not self.telegram_config['enabled']:
            return
        
        print(f"\n{Fore.CYAN}🤖 Хотите отправить прокси в Telegram?{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}1. Да, отправить одним файлом{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}2. Да, отправить тремя файлами (раздельно){Style.RESET_ALL}")
        print(f"{Fore.YELLOW}3. Нет, пропустить{Style.RESET_ALL}")
        
        choice = input(f"\n{Fore.GREEN}👉 Выберите формат отправки: {Style.RESET_ALL}")
        
        if choice == '1':
            success, message = self.send_proxies_to_telegram()
            if success:
                print(f"{Fore.GREEN}{message}{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}{message}{Style.RESET_ALL}")
        
        elif choice == '2':
            success, message = self.send_split_proxies_to_telegram()
            if success:
                print(f"{Fore.GREEN}{message}{Style.RESET_ALL}")
            else:
                print(f"{Fore.RED}{message}{Style.RESET_ALL}")
        
        input(f"\n{Fore.YELLOW}⏎ Нажмите Enter для продолжения...")

# Для краткости опускаю остальные методы (они остаются без изменений)
# В реальном коде должны быть все методы из предыдущей версии

def main():
    try:
        grabber = HogoProxyGrabber()
        grabber.show_menu()
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}🛑 Программа остановлена пользователем{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}💥 Критическая ошибка: {e}{Style.RESET_ALL}")

if __name__ == "__main__":
    main()
