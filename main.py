
import os
import sys
import json
import time
import math
import random
import string
import hashlib
import secrets
import sqlite3
import logging
import datetime
import threading
import subprocess
import zipfile
import tarfile
import shutil
import re
import ipaddress
from functools import wraps
from pathlib import Path
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from flask import (
    Flask, render_template, request, redirect, url_for, 
    flash, jsonify, session, g, send_file, abort, make_response
)
from flask_socketio import SocketIO, emit, join_room, leave_room
from jinja2 import DictLoader

# endregion

# region ==================== CONFIGURATION ====================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'nestpanel.db')
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
SERVERS_DIR = os.path.join(BASE_DIR, 'static', 'servers')
BACKUPS_DIR = os.path.join(BASE_DIR, 'static', 'backups')

ALLOWED_EXTENSIONS = {'py', 'pyw', 'pyc', 'php', 'phtml', 'php3', 'php4', 'php5', 'php7', 'php8',
                      'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'json', 'xml', 'yaml', 'yml',
                      'html', 'htm', 'css', 'scss', 'sass', 'less', 'sql', 'md', 'txt', 'ini',
                      'conf', 'cfg', 'log', 'sh', 'bash', 'env', 'dockerfile', 'gitignore'}

RUNTIMES = {
    'python': {
        'name': 'Python',
        'icon': 'fab fa-python',
        'extensions': ['.py', '.pyw', '.pyc', '.pyo', '.pyd'],
        'default_cmd': 'python {main_file}',
        'color': '#3776ab'
    },
    'php': {
        'name': 'PHP',
        'icon': 'fab fa-php',
        'extensions': ['.php', '.phtml', '.php3', '.php4', '.php5', '.php7', '.php8'],
        'default_cmd': 'php -S 0.0.0.0:{port} -t {dir}',
        'color': '#777bb4'
    },
    'nodejs': {
        'name': 'Node.js',
        'icon': 'fab fa-node-js',
        'extensions': ['.js', '.mjs', '.cjs', '.jsx'],
        'default_cmd': 'node {main_file}',
        'color': '#339933'
    }
}

THEMES = {
    'dark': {'name': 'Dark', 'bg': '#0f172a', 'card': '#1e293b', 'text': '#e2e8f0', 'accent': '#3b82f6'},
    'light': {'name': 'Light', 'bg': '#f8fafc', 'card': '#ffffff', 'text': '#1e293b', 'accent': '#3b82f6'},
    'blue': {'name': 'Blue', 'bg': '#0c1a3c', 'card': '#162044', 'text': '#c7d6e6', 'accent': '#4fc3f7'},
    'purple': {'name': 'Purple', 'bg': '#1a0b2e', 'card': '#2d1b4e', 'text': '#e0d4f7', 'accent': '#b388ff'},
    'green': {'name': 'Green', 'bg': '#0a1f0a', 'card': '#143214', 'text': '#c8e6c9', 'accent': '#69f0ae'},
    'orange': {'name': 'Orange', 'bg': '#1f1205', 'card': '#3d2310', 'text': '#ffe0b2', 'accent': '#ff9800'},
    'cyber': {'name': 'Cyber', 'bg': '#050510', 'card': '#0a0a20', 'text': '#00ffcc', 'accent': '#ff00ff'},
    'matrix': {'name': 'Matrix', 'bg': '#000000', 'card': '#0a1a0a', 'text': '#00ff41', 'accent': '#00cc33'},
    'ocean': {'name': 'Ocean', 'bg': '#001525', 'card': '#002a3f', 'text': '#b3e5fc', 'accent': '#00bcd4'}
}

TRANSLATIONS = {
    'ar': {
        'app_name': 'نست بانل',
        'dashboard': 'لوحة التحكم',
        'servers': 'السيرفرات',
        'users': 'المستخدمين',
        'admins': 'المسؤولين',
        'console': 'الكونسول',
        'files': 'الملفات',
        'databases': 'قواعد البيانات',
        'schedules': 'المهام المجدولة',
        'backups': 'النسخ الاحتياطية',
        'network': 'الشبكة',
        'startup': 'بدء التشغيل',
        'settings': 'الإعدادات',
        'activity': 'النشاط',
        'themes': 'الثيمات',
        'languages': 'اللغات',
        'telegram': 'تيليجرام',
        'api': 'API',
        'security': 'الأمان',
        'logs': 'السجلات',
        'logout': 'تسجيل الخروج',
        'login': 'تسجيل الدخول',
        'username': 'اسم المستخدم',
        'password': 'كلمة المرور',
        'email': 'البريد الإلكتروني',
        'submit': 'إرسال',
        'cancel': 'إلغاء',
        'save': 'حفظ',
        'delete': 'حذف',
        'edit': 'تعديل',
        'create': 'إنشاء',
        'search': 'بحث',
        'status': 'الحالة',
        'online': 'متصل',
        'offline': 'غير متصل',
        'starting': 'جاري التشغيل',
        'stopping': 'جاري الإيقاف',
        'running': 'يعمل',
        'stopped': 'متوقف',
        'cpu': 'المعالج',
        'ram': 'الذاكرة',
        'disk': 'التخزين',
        'traffic': 'الحركة',
        'total_servers': 'إجمالي السيرفرات',
        'total_users': 'إجمالي المستخدمين',
        'active_users': 'المستخدمين النشطين',
        'server_name': 'اسم السيرفر',
        'owner': 'المالك',
        'port': 'المنفذ',
        'actions': 'الإجراءات',
        'start': 'تشغيل',
        'stop': 'إيقاف',
        'restart': 'إعادة تشغيل',
        'kill': 'إنهاء',
        'command': 'أمر',
        'upload': 'رفع',
        'download': 'تحميل',
        'rename': 'إعادة تسمية',
        'copy': 'نسخ',
        'move': 'نقل',
        'zip': 'ضغط',
        'unzip': 'فك الضغط',
        'new_folder': 'مجلد جديد',
        'new_file': 'ملف جديد',
        'permissions': 'الصلاحيات',
        'drag_drop': 'اسحب وأفلت هنا',
        'preview': 'معاينة',
        'create_backup': 'إنشاء نسخة احتياطية',
        'restore': 'استعادة',
        'auto_backup': 'نسخ احتياطي تلقائي',
        'cron_expression': 'تعبير Cron',
        'last_run': 'آخر تشغيل',
        'next_run': 'التشغيل التالي',
        'enabled': 'مفعل',
        'disabled': 'معطل',
        'ip_address': 'عنوان IP',
        'bandwidth': 'النطاق الترددي',
        'ping': 'زمن الاستجابة',
        'connections': 'الاتصالات',
        'startup_cmd': 'أمر بدء التشغيل',
        'env_vars': 'متغيرات البيئة',
        'runtime': 'بيئة التشغيل',
        'description': 'الوصف',
        'limits': 'الحدود',
        'reinstall': 'إعادة التثبيت',
        'maintenance': 'صيانة',
        'captcha': 'رمز التحقق',
        'invalid_captcha': 'رمز التحقق غير صحيح',
        'login_success': 'تم تسجيل الدخول بنجاح',
        'logout_success': 'تم تسجيل الخروج بنجاح',
        'unauthorized': 'غير مصرح',
        'not_found': 'غير موجود',
        'server_error': 'خطأ في الخادم',
        'confirm_delete': 'هل أنت متأكد من الحذف؟',
        'yes': 'نعم',
        'no': 'لا',
        'welcome': 'مرحباً',
        'profile': 'الملف الشخصي',
        'notifications': 'الإشعارات',
        'mark_all_read': 'تحديد الكل كمقروء',
        'no_notifications': 'لا توجد إشعارات',
        'all_rights_reserved': 'جميع الحقوق محفوظة',
        'version': 'الإصدار',
        'back_to_dashboard': 'العودة للوحة التحكم',
        'status_page': 'صفحة الحالة',
        'uptime': 'وقت التشغيل',
        'response_time': 'زمن الاستجابة',
        'created_at': 'تاريخ الإنشاء',
        'expires_at': 'تاريخ الانتهاء',
        'account_status': 'حالة الحساب',
        'active': 'نشط',
        'suspended': 'موقوف',
        'max_servers': 'الحد الأقصى للسيرفرات',
        'max_ram': 'الحد الأقصى للرام',
        'max_cpu': 'الحد الأقصى للمعالج',
        'max_disk': 'الحد الأقصى للتخزين',
        'max_databases': 'الحد الأقصى لقواعد البيانات',
        'max_backups': 'الحد الأقصى للنسخ الاحتياطية',
        'max_ports': 'الحد الأقصى للمنافذ',
        'user_count': 'عدد المستخدمين',
        'create_user': 'إنشاء مستخدم',
        'create_server': 'إنشاء سيرفر',
        'edit_user': 'تعديل مستخدم',
        'edit_server': 'تعديل سيرفر',
        'delete_user': 'حذف مستخدم',
        'delete_server': 'حذف سيرفر',
        'user_created': 'تم إنشاء المستخدم بنجاح',
        'server_created': 'تم إنشاء السيرفر بنجاح',
        'user_deleted': 'تم حذف المستخدم بنجاح',
        'server_deleted': 'تم حذف السيرفر بنجاح',
        'backup_created': 'تم إنشاء النسخة الاحتياطية بنجاح',
        'file_uploaded': 'تم رفع الملف بنجاح',
        'file_deleted': 'تم حذف الملف بنجاح',
        'settings_saved': 'تم حفظ الإعدادات بنجاح',
        'error_occurred': 'حدث خطأ',
        'type_command': 'اكتب أمراً...',
        'console_output': 'مخرجات الكونسول',
        'auto_scroll': 'تمرير تلقائي',
        'clear_console': 'مسح الكونسول',
        'server_info': 'معلومات السيرفر',
        'resource_usage': 'استخدام الموارد',
        'recent_activity': 'آخر النشاطات',
        'view_all': 'عرض الكل',
        'no_data': 'لا توجد بيانات',
        'loading': 'جاري التحميل...',
        'refresh': 'تحديث',
        'copy_success': 'تم النسخ بنجاح',
        'select_all': 'تحديد الكل',
        'upload_file': 'رفع ملف',
        'upload_folder': 'رفع مجلد',
        'root_directory': 'المجلد الرئيسي',
        'go_back': 'رجوع',
        'size': 'الحجم',
        'modified': 'تاريخ التعديل',
        'name': 'الاسم',
        'type': 'النوع',
        'folder': 'مجلد',
        'file': 'ملف',
        'open': 'فتح',
        'close': 'إغلاق',
        'apply': 'تطبيق',
        'reset': 'إعادة تعيين',
        'custom': 'مخصص',
        'default': 'افتراضي',
        'system_settings': 'إعدادات النظام',
        'site_name': 'اسم الموقع',
        'site_logo': 'شعار الموقع',
        'site_url': 'رابط الموقع',
        'maintenance_mode': 'وضع الصيانة',
        'maintenance_message': 'رسالة الصيانة',
        'save_settings': 'حفظ الإعدادات',
        'appearance': 'المظهر',
        'language': 'اللغة',
        'theme': 'الثيم',
        'dark_mode': 'الوضع الليلي',
        'light_mode': 'الوضع النهاري',
        'system_default': 'إعدادات النظام',
        'no_servers': 'لا توجد سيرفرات',
        'create_first_server': 'أنشئ سيرفرك الأول',
        'server_limit_reached': 'لقد وصلت للحد الأقصى من السيرفرات',
        'resource_limit': 'حد الموارد',
        'used': 'مستخدم',
        'available': 'متاح',
        'percentage': 'النسبة',
        'system_info': 'معلومات النظام',
        'hostname': 'اسم المضيف',
        'platform': 'النظام',
        'python_version': 'إصدار بايثون',
        'flask_version': 'إصدار فلاسك',
        'sqlite_version': 'إصدار SQLite',
        'total_memory': 'إجمالي الذاكرة',
        'disk_space': 'مساحة القرص',
        'network_stats': 'إحصائيات الشبكة',
        'api_keys': 'مفاتيح API',
        'create_api_key': 'إنشاء مفتاح API',
        'api_key_name': 'اسم المفتاح',
        'permissions': 'الصلاحيات',
        'rate_limit': 'حد الطلبات',
        'last_used': 'آخر استخدام',
        'requests_count': 'عدد الطلبات',
        'regenerate': 'إعادة التوليد',
        'revoke': 'إلغاء',
        'api_documentation': 'توثيق API',
        'endpoint': 'نقطة النهاية',
        'method': 'الطريقة',
        'parameters': 'المعلمات',
        'response': 'الاستجابة',
        'example': 'مثال',
        'bot_token': 'توكن البوت',
        'owner_id': 'معرف المالك',
        'telegram_settings': 'إعدادات تيليجرام',
        'bot_commands': 'أوامر البوت',
        'notifications_settings': 'إعدادات الإشعارات',
        'server_start': 'تشغيل السيرفر',
        'server_stop': 'إيقاف السيرفر',
        'server_restart': 'إعادة تشغيل السيرفر',
        'server_crash': 'تعطل السيرفر',
        'user_login': 'تسجيل دخول المستخدم',
        'backup_complete': 'اكتمال النسخ الاحتياطي',
        'send_test': 'إرسال اختبار',
        'connection_error': 'خطأ في الاتصال',
        'reconnecting': 'إعادة الاتصال...',
        'connected': 'متصل',
        'disconnected': 'غير متصل',
        'session_expired': 'انتهت الجلسة',
        'invalid_credentials': 'بيانات الاعتماد غير صحيحة',
        'access_denied': 'الوصول مرفوض',
        'forbidden': 'محظور',
        'bad_request': 'طلب غير صالح',
        'not_allowed': 'غير مسموح',
        'rate_limited': 'تم تجاوز الحد المسموح',
        'success': 'نجاح',
        'warning': 'تحذير',
        'error': 'خطأ',
        'info': 'معلومات',
        'confirm': 'تأكيد',
        'are_you_sure': 'هل أنت متأكد؟',
        'action_irreversible': 'هذا الإجراء لا يمكن التراجع عنه',
        'continue': 'متابعة',
        'back': 'رجوع',
        'done': 'تم',
        'pending': 'معلق',
        'processing': 'جاري المعالجة',
        'completed': 'مكتمل',
        'failed': 'فاشل',
        'unknown': 'غير معروف',
        'never': 'أبداً',
        'just_now': 'الآن',
        'minutes_ago': 'دقيقة/دقائق مضت',
        'hours_ago': 'ساعة/ساعات مضت',
        'days_ago': 'يوم/أيام مضت',
        'ago': 'منذ',
        'in': 'في',
        'and': 'و',
        'or': 'أو',
        'of': 'من',
        'to': 'إلى',
        'from': 'من',
        'with': 'مع',
        'without': 'بدون',
        'all': 'الكل',
        'none': 'لا شيء',
        'more': 'المزيد',
        'less': 'أقل',
        'show': 'عرض',
        'hide': 'إخفاء',
        'expand': 'توسيع',
        'collapse': 'طي',
        'next': 'التالي',
        'previous': 'السابق',
        'first': 'الأول',
        'last': 'الأخير',
        'page': 'صفحة',
        'of_pages': 'من',
        'per_page': 'لكل صفحة',
        'items': 'عناصر',
        'showing': 'عرض',
        'entries': 'مدخلات',
        'filtered': 'مفلتر',
        'total_entries': 'إجمالي المدخلات',
        'no_matching': 'لا توجد نتائج مطابقة',
        'search_placeholder': 'اكتب للبحث...',
        'clear_search': 'مسح البحث',
        'sort_by': 'ترتيب حسب',
        'sort_asc': 'تصاعدي',
        'sort_desc': 'تنازلي',
        'filter': 'تصفية',
        'clear_filters': 'مسح التصفية',
        'date_range': 'نطاق التاريخ',
        'from_date': 'من تاريخ',
        'to_date': 'إلى تاريخ',
        'today': 'اليوم',
        'yesterday': 'أمس',
        'this_week': 'هذا الأسبوع',
        'last_week': 'الأسبوع الماضي',
        'this_month': 'هذا الشهر',
        'last_month': 'الشهر الماضي',
        'this_year': 'هذا العام',
        'last_year': 'العام الماضي',
        'custom_range': 'نطاق مخصص',
        'select_date': 'اختر التاريخ',
        'select_time': 'اختر الوقت',
        'select_datetime': 'اختر التاريخ والوقت',
        'invalid_date': 'تاريخ غير صالح',
        'invalid_time': 'وقت غير صالح',
        'invalid_datetime': 'تاريخ ووقت غير صالح',
        'date_format': 'YYYY-MM-DD',
        'time_format': 'HH:MM:SS',
        'datetime_format': 'YYYY-MM-DD HH:MM:SS',
        'timezone': 'المنطقة الزمنية',
        'utc': 'التوقيت العالمي',
        'local': 'المحلي',
    },
    'en': {
        'app_name': 'NestPanel',
        'dashboard': 'Dashboard',
        'servers': 'Servers',
        'users': 'Users',
        'admins': 'Admins',
        'console': 'Console',
        'files': 'Files',
        'databases': 'Databases',
        'schedules': 'Schedules',
        'backups': 'Backups',
        'network': 'Network',
        'startup': 'Startup',
        'settings': 'Settings',
        'activity': 'Activity',
        'themes': 'Themes',
        'languages': 'Languages',
        'telegram': 'Telegram',
        'api': 'API',
        'security': 'Security',
        'logs': 'Logs',
        'logout': 'Logout',
        'login': 'Login',
        'username': 'Username',
        'password': 'Password',
        'email': 'Email',
        'submit': 'Submit',
        'cancel': 'Cancel',
        'save': 'Save',
        'delete': 'Delete',
        'edit': 'Edit',
        'create': 'Create',
        'search': 'Search',
        'status': 'Status',
        'online': 'Online',
        'offline': 'Offline',
        'starting': 'Starting',
        'stopping': 'Stopping',
        'running': 'Running',
        'stopped': 'Stopped',
        'cpu': 'CPU',
        'ram': 'RAM',
        'disk': 'Disk',
        'traffic': 'Traffic',
        'total_servers': 'Total Servers',
        'total_users': 'Total Users',
        'active_users': 'Active Users',
        'server_name': 'Server Name',
        'owner': 'Owner',
        'port': 'Port',
        'actions': 'Actions',
        'start': 'Start',
        'stop': 'Stop',
        'restart': 'Restart',
        'kill': 'Kill',
        'command': 'Command',
        'upload': 'Upload',
        'download': 'Download',
        'rename': 'Rename',
        'copy': 'Copy',
        'move': 'Move',
        'zip': 'Zip',
        'unzip': 'Unzip',
        'new_folder': 'New Folder',
        'new_file': 'New File',
        'permissions': 'Permissions',
        'drag_drop': 'Drag & Drop here',
        'preview': 'Preview',
        'create_backup': 'Create Backup',
        'restore': 'Restore',
        'auto_backup': 'Auto Backup',
        'cron_expression': 'Cron Expression',
        'last_run': 'Last Run',
        'next_run': 'Next Run',
        'enabled': 'Enabled',
        'disabled': 'Disabled',
        'ip_address': 'IP Address',
        'bandwidth': 'Bandwidth',
        'ping': 'Ping',
        'connections': 'Connections',
        'startup_cmd': 'Startup Command',
        'env_vars': 'Environment Variables',
        'runtime': 'Runtime',
        'description': 'Description',
        'limits': 'Limits',
        'reinstall': 'Reinstall',
        'maintenance': 'Maintenance',
        'captcha': 'Captcha',
        'invalid_captcha': 'Invalid captcha',
        'login_success': 'Login successful',
        'logout_success': 'Logout successful',
        'unauthorized': 'Unauthorized',
        'not_found': 'Not found',
        'server_error': 'Server error',
        'confirm_delete': 'Are you sure you want to delete?',
        'yes': 'Yes',
        'no': 'No',
        'welcome': 'Welcome',
        'profile': 'Profile',
        'notifications': 'Notifications',
        'mark_all_read': 'Mark all as read',
        'no_notifications': 'No notifications',
        'all_rights_reserved': 'All rights reserved',
        'version': 'Version',
        'back_to_dashboard': 'Back to Dashboard',
        'status_page': 'Status Page',
        'uptime': 'Uptime',
        'response_time': 'Response Time',
        'created_at': 'Created At',
        'expires_at': 'Expires At',
        'account_status': 'Account Status',
        'active': 'Active',
        'suspended': 'Suspended',
        'max_servers': 'Max Servers',
        'max_ram': 'Max RAM',
        'max_cpu': 'Max CPU',
        'max_disk': 'Max Disk',
        'max_databases': 'Max Databases',
        'max_backups': 'Max Backups',
        'max_ports': 'Max Ports',
        'user_count': 'User Count',
        'create_user': 'Create User',
        'create_server': 'Create Server',
        'edit_user': 'Edit User',
        'edit_server': 'Edit Server',
        'delete_user': 'Delete User',
        'delete_server': 'Delete Server',
        'user_created': 'User created successfully',
        'server_created': 'Server created successfully',
        'user_deleted': 'User deleted successfully',
        'server_deleted': 'Server deleted successfully',
        'backup_created': 'Backup created successfully',
        'file_uploaded': 'File uploaded successfully',
        'file_deleted': 'File deleted successfully',
        'settings_saved': 'Settings saved successfully',
        'error_occurred': 'An error occurred',
        'type_command': 'Type a command...',
        'console_output': 'Console Output',
        'auto_scroll': 'Auto Scroll',
        'clear_console': 'Clear Console',
        'server_info': 'Server Info',
        'resource_usage': 'Resource Usage',
        'recent_activity': 'Recent Activity',
        'view_all': 'View All',
        'no_data': 'No data',
        'loading': 'Loading...',
        'refresh': 'Refresh',
        'copy_success': 'Copied successfully',
        'select_all': 'Select All',
        'upload_file': 'Upload File',
        'upload_folder': 'Upload Folder',
        'root_directory': 'Root Directory',
        'go_back': 'Go Back',
        'size': 'Size',
        'modified': 'Modified',
        'name': 'Name',
        'type': 'Type',
        'folder': 'Folder',
        'file': 'File',
        'open': 'Open',
        'close': 'Close',
        'apply': 'Apply',
        'reset': 'Reset',
        'custom': 'Custom',
        'default': 'Default',
        'system_settings': 'System Settings',
        'site_name': 'Site Name',
        'site_logo': 'Site Logo',
        'site_url': 'Site URL',
        'maintenance_mode': 'Maintenance Mode',
        'maintenance_message': 'Maintenance Message',
        'save_settings': 'Save Settings',
        'appearance': 'Appearance',
        'language': 'Language',
        'theme': 'Theme',
        'dark_mode': 'Dark Mode',
        'light_mode': 'Light Mode',
        'system_default': 'System Default',
        'no_servers': 'No servers',
        'create_first_server': 'Create your first server',
        'server_limit_reached': 'You have reached the maximum number of servers',
        'resource_limit': 'Resource Limit',
        'used': 'Used',
        'available': 'Available',
        'percentage': 'Percentage',
        'system_info': 'System Info',
        'hostname': 'Hostname',
        'platform': 'Platform',
        'python_version': 'Python Version',
        'flask_version': 'Flask Version',
        'sqlite_version': 'SQLite Version',
        'total_memory': 'Total Memory',
        'disk_space': 'Disk Space',
        'network_stats': 'Network Stats',
        'api_keys': 'API Keys',
        'create_api_key': 'Create API Key',
        'api_key_name': 'API Key Name',
        'permissions': 'Permissions',
        'rate_limit': 'Rate Limit',
        'last_used': 'Last Used',
        'requests_count': 'Requests Count',
        'regenerate': 'Regenerate',
        'revoke': 'Revoke',
        'api_documentation': 'API Documentation',
        'endpoint': 'Endpoint',
        'method': 'Method',
        'parameters': 'Parameters',
        'response': 'Response',
        'example': 'Example',
        'bot_token': 'Bot Token',
        'owner_id': 'Owner ID',
        'telegram_settings': 'Telegram Settings',
        'bot_commands': 'Bot Commands',
        'notifications_settings': 'Notifications Settings',
        'server_start': 'Server Start',
        'server_stop': 'Server Stop',
        'server_restart': 'Server Restart',
        'server_crash': 'Server Crash',
        'user_login': 'User Login',
        'backup_complete': 'Backup Complete',
        'send_test': 'Send Test',
        'connection_error': 'Connection error',
        'reconnecting': 'Reconnecting...',
        'connected': 'Connected',
        'disconnected': 'Disconnected',
        'session_expired': 'Session expired',
        'invalid_credentials': 'Invalid credentials',
        'access_denied': 'Access denied',
        'forbidden': 'Forbidden',
        'bad_request': 'Bad request',
        'not_allowed': 'Not allowed',
        'rate_limited': 'Rate limit exceeded',
        'success': 'Success',
        'warning': 'Warning',
        'error': 'Error',
        'info': 'Info',
        'confirm': 'Confirm',
        'are_you_sure': 'Are you sure?',
        'action_irreversible': 'This action cannot be undone',
        'continue': 'Continue',
        'back': 'Back',
        'done': 'Done',
        'pending': 'Pending',
        'processing': 'Processing',
        'completed': 'Completed',
        'failed': 'Failed',
        'unknown': 'Unknown',
        'never': 'Never',
        'just_now': 'Just now',
        'minutes_ago': 'minutes ago',
        'hours_ago': 'hours ago',
        'days_ago': 'days ago',
        'ago': 'ago',
        'in': 'in',
        'and': 'and',
        'or': 'or',
        'of': 'of',
        'to': 'to',
        'from': 'from',
        'with': 'with',
        'without': 'without',
        'all': 'All',
        'none': 'None',
        'more': 'More',
        'less': 'Less',
        'show': 'Show',
        'hide': 'Hide',
        'expand': 'Expand',
        'collapse': 'Collapse',
        'next': 'Next',
        'previous': 'Previous',
        'first': 'First',
        'last': 'Last',
        'page': 'Page',
        'of_pages': 'of',
        'per_page': 'per page',
        'items': 'items',
        'showing': 'Showing',
        'entries': 'entries',
        'filtered': 'filtered',
        'total_entries': 'total entries',
        'no_matching': 'No matching records found',
        'search_placeholder': 'Type to search...',
        'clear_search': 'Clear search',
        'sort_by': 'Sort by',
        'sort_asc': 'Ascending',
        'sort_desc': 'Descending',
        'filter': 'Filter',
        'clear_filters': 'Clear filters',
        'date_range': 'Date range',
        'from_date': 'From date',
        'to_date': 'To date',
        'today': 'Today',
        'yesterday': 'Yesterday',
        'this_week': 'This week',
        'last_week': 'Last week',
        'this_month': 'This month',
        'last_month': 'Last month',
        'this_year': 'This year',
        'last_year': 'Last year',
        'custom_range': 'Custom range',
        'select_date': 'Select date',
        'select_time': 'Select time',
        'select_datetime': 'Select date & time',
        'invalid_date': 'Invalid date',
        'invalid_time': 'Invalid time',
        'invalid_datetime': 'Invalid datetime',
        'date_format': 'YYYY-MM-DD',
        'time_format': 'HH:MM:SS',
        'datetime_format': 'YYYY-MM-DD HH:MM:SS',
        'timezone': 'Timezone',
        'utc': 'UTC',
        'local': 'Local',
    }
}

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'nestpanel-secret-key-change-in-production')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024  # 500MB max upload

# ==================== EMBEDDED HTML TEMPLATES ====================
# All templates are embedded in this single file - no external template files needed

from jinja2 import DictLoader

TEMPLATES = {
    'base.html': r'''<!DOCTYPE html>
<html lang="{{ current_lang }}" dir="{% if current_lang == 'ar' %}rtl{% else %}ltr{% endif %}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}{{ app_name }}{% endblock %}</title>
    
    <!-- Tailwind CSS -->
    <script src="https://cdn.tailwindcss.com"></script>
    
    <!-- Font Awesome -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    
    <!-- Monaco Editor -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.44.0/min/vs/loader.min.js"></script>
    
    <!-- Chart.js -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    
    <!-- Socket.IO -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.7.5/socket.io.js"></script>
    
    <script>
        tailwind.config = {
            darkMode: 'class',
            theme: {
                extend: {
                    colors: {
                        primary: '{{ theme.accent }}',
                        bg: '{{ theme.bg }}',
                        card: '{{ theme.card }}',
                        txt: '{{ theme.text }}',
                    }
                }
            }
        }
    </script>
    
    <style>
        :root {
            --bg: {{ theme.bg }};
            --card: {{ theme.card }};
            --text: {{ theme.text }};
            --accent: {{ theme.accent }};
        }
        
        * {
            scrollbar-width: thin;
            scrollbar-color: rgba(255,255,255,0.2) transparent;
        }
        
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: transparent;
        }
        
        ::-webkit-scrollbar-thumb {
            background: rgba(255,255,255,0.2);
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(255,255,255,0.3);
        }
        
        body {
            background-color: var(--bg);
            color: var(--text);
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
        }
        
        .card {
            background-color: var(--card);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 12px;
            transition: all 0.3s ease;
        }
        
        .card:hover {
            border-color: rgba(255,255,255,0.15);
            box-shadow: 0 8px 32px rgba(0,0,0,0.3);
        }
        
        .sidebar-link {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 10px 16px;
            border-radius: 8px;
            transition: all 0.2s ease;
            color: rgba(255,255,255,0.6);
            text-decoration: none;
        }
        
        .sidebar-link:hover, .sidebar-link.active {
            background: rgba(255,255,255,0.08);
            color: var(--accent);
        }
        
        .btn-primary {
            background: linear-gradient(135deg, var(--accent), color-mix(in srgb, var(--accent) 70%, white));
            color: white;
            padding: 8px 20px;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            transition: all 0.2s;
            font-weight: 500;
        }
        
        .btn-primary:hover {
            opacity: 0.9;
            transform: translateY(-1px);
        }
        
        .btn-danger {
            background: linear-gradient(135deg, #ef4444, #dc2626);
            color: white;
            padding: 8px 20px;
            border-radius: 8px;
            border: none;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-secondary {
            background: rgba(255,255,255,0.08);
            color: var(--text);
            padding: 8px 20px;
            border-radius: 8px;
            border: 1px solid rgba(255,255,255,0.1);
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-secondary:hover {
            background: rgba(255,255,255,0.12);
        }
        
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            display: inline-block;
        }
        
        .status-running { background-color: #22c55e; box-shadow: 0 0 8px #22c55e66; }
        .status-stopped { background-color: #6b7280; }
        .status-starting { background-color: #3b82f6; animation: pulse 1.5s infinite; }
        .status-stopping { background-color: #f59e0b; animation: pulse 1.5s infinite; }
        .status-crashed { background-color: #ef4444; box-shadow: 0 0 8px #ef444466; }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.4; }
        }
        
        .console-output {
            font-family: 'Consolas', 'Monaco', monospace;
            background: #0a0a0a;
            color: #e0e0e0;
            padding: 16px;
            border-radius: 8px;
            min-height: 400px;
            max-height: 600px;
            overflow-y: auto;
            white-space: pre-wrap;
            word-break: break-all;
            line-height: 1.6;
        }
        
        .console-input {
            background: #0a0a0a;
            border: 1px solid #333;
            color: #e0e0e0;
            padding: 10px 16px;
            border-radius: 8px;
            width: 100%;
            font-family: 'Consolas', monospace;
        }
        
        .console-input:focus {
            outline: none;
            border-color: var(--accent);
        }
        
        .progress-bar {
            height: 8px;
            border-radius: 4px;
            background: rgba(255,255,255,0.1);
            overflow: hidden;
        }
        
        .progress-fill {
            height: 100%;
            border-radius: 4px;
            transition: width 0.5s ease;
        }
        
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            background: rgba(0,0,0,0.7);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        
        .modal.active {
            display: flex;
        }
        
        .modal-content {
            background: var(--card);
            border-radius: 16px;
            padding: 24px;
            max-width: 600px;
            width: 90%;
            max-height: 80vh;
            overflow-y: auto;
        }
        
        .toast-container {
            position: fixed;
            top: 20px;
            left: 20px;
            z-index: 9999;
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        
        .toast {
            padding: 12px 20px;
            border-radius: 8px;
            color: white;
            font-weight: 500;
            animation: slideIn 0.3s ease;
            cursor: pointer;
        }
        
        @keyframes slideIn {
            from { transform: translateX(-100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        
        @keyframes fadeOut {
            from { opacity: 1; }
            to { opacity: 0; }
        }
        
        .toast.hiding {
            animation: fadeOut 0.3s ease forwards;
        }
        
        .toast.success { background: linear-gradient(135deg, #22c55e, #16a34a); }
        .toast.error { background: linear-gradient(135deg, #ef4444, #dc2626); }
        .toast.warning { background: linear-gradient(135deg, #f59e0b, #d97706); }
        .toast.info { background: linear-gradient(135deg, #3b82f6, #2563eb); }
        
        .file-item {
            display: flex;
            align-items: center;
            padding: 10px 16px;
            border-radius: 8px;
            transition: all 0.2s;
            cursor: pointer;
        }
        
        .file-item:hover {
            background: rgba(255,255,255,0.05);
        }
        
        .file-item.selected {
            background: rgba(59, 130, 246, 0.15);
        }
        
        .breadcrumb-item {
            color: rgba(255,255,255,0.5);
            transition: color 0.2s;
        }
        
        .breadcrumb-item:hover {
            color: var(--accent);
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
            gap: 16px;
        }
        
        .stat-card {
            padding: 20px;
            border-radius: 12px;
            position: relative;
            overflow: hidden;
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: 0;
            right: 0;
            width: 100px;
            height: 100px;
            border-radius: 50%;
            background: linear-gradient(135deg, transparent, rgba(255,255,255,0.05));
            transform: translate(30%, -30%);
        }
        
        .activity-item {
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }
        
        .activity-item:last-child {
            border-bottom: none;
        }
        
        .sidebar {
            width: 260px;
            min-height: 100vh;
            background: var(--card);
            border-right: 1px solid rgba(255,255,255,0.08);
            position: fixed;
            top: 0;
            {% if current_lang == 'ar' %}right{% else %}left{% endif %}: 0;
            z-index: 100;
            overflow-y: auto;
            transition: transform 0.3s ease;
        }
        
        .main-content {
            margin-{% if current_lang == 'ar' %}right{% else %}left{% endif %}: 260px;
            min-height: 100vh;
            padding: 24px;
        }
        
        .topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 16px 24px;
            background: var(--card);
            border-radius: 12px;
            margin-bottom: 24px;
        }
        
        .dropdown-menu {
            position: absolute;
            top: 100%;
            {% if current_lang == 'ar' %}left{% else %}right{% endif %}: 0;
            background: var(--card);
            border: 1px solid rgba(255,255,255,0.1);
            border-radius: 12px;
            min-width: 220px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.4);
            display: none;
            overflow: hidden;
            z-index: 200;
        }
        
        .dropdown-menu.active {
            display: block;
        }
        
        .dropdown-item {
            padding: 10px 16px;
            display: flex;
            align-items: center;
            gap: 10px;
            color: var(--text);
            text-decoration: none;
            transition: all 0.2s;
        }
        
        .dropdown-item:hover {
            background: rgba(255,255,255,0.08);
            color: var(--accent);
        }
        
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX({% if current_lang == 'ar' %}100%{% else %}-100%{% endif %});
            }
            .sidebar.active {
                transform: translateX(0);
            }
            .main-content {
                margin-{% if current_lang == 'ar' %}right{% else %}left{% endif %}: 0;
            }
        }
    </style>
    
    {% block extra_head %}{% endblock %}
</head>
<body>
    <div class="toast-container" id="toastContainer"></div>
    
    {% if session.user_id %}
    <!-- Sidebar -->
    <aside class="sidebar" id="sidebar">
        <div class="p-4">
            <div class="flex items-center gap-3 mb-8 px-2">
                <div class="w-10 h-10 rounded-xl flex items-center justify-center" 
                     style="background: linear-gradient(135deg, var(--accent), color-mix(in srgb, var(--accent) 70%, white));">
                    <i class="fas fa-server text-white"></i>
                </div>
                <div>
                    <h1 class="font-bold text-lg" style="color: var(--text);">{{ app_name }}</h1>
                    <p class="text-xs opacity-50">v{{ app_version }}</p>
                </div>
            </div>
            
            <nav class="space-y-1">
                <a href="{{ url_for('dashboard') }}" class="sidebar-link {% if request.endpoint == 'dashboard' %}active{% endif %}">
                    <i class="fas fa-chart-line w-5 text-center"></i>
                    <span>{{ t('dashboard') }}</span>
                </a>
                
                <a href="{{ url_for('servers_list') }}" class="sidebar-link {% if request.endpoint in ('servers_list', 'server_view', 'server_create', 'server_edit', 'server_files') %}active{% endif %}">
                    <i class="fas fa-server w-5 text-center"></i>
                    <span>{{ t('servers') }}</span>
                </a>
                
                {% if session.role in ('owner', 'admin') %}
                <a href="{{ url_for('users_list') }}" class="sidebar-link {% if request.endpoint in ('users_list', 'user_create', 'user_edit') %}active{% endif %}">
                    <i class="fas fa-users w-5 text-center"></i>
                    <span>{{ t('users') }}</span>
                </a>
                {% endif %}
                
                {% if session.role == 'owner' %}
                <a href="{{ url_for('settings_page') }}" class="sidebar-link {% if request.endpoint == 'settings_page' %}active{% endif %}">
                    <i class="fas fa-cog w-5 text-center"></i>
                    <span>{{ t('settings') }}</span>
                </a>
                
                <a href="{{ url_for('logs_page') }}" class="sidebar-link {% if request.endpoint == 'logs_page' %}active{% endif %}">
                    <i class="fas fa-clipboard-list w-5 text-center"></i>
                    <span>{{ t('logs') }}</span>
                </a>
                
                <a href="{{ url_for('api_docs') }}" class="sidebar-link {% if request.endpoint == 'api_docs' %}active{% endif %}">
                    <i class="fas fa-code w-5 text-center"></i>
                    <span>{{ t('api') }}</span>
                </a>
                {% endif %}
                
                <a href="{{ url_for('status_page') }}" class="sidebar-link" target="_blank">
                    <i class="fas fa-signal w-5 text-center"></i>
                    <span>{{ t('status_page') }}</span>
                </a>
                
                <div class="pt-4 mt-4 border-t border-white/10">
                    <a href="{{ url_for('logout') }}" class="sidebar-link text-red-400">
                        <i class="fas fa-sign-out-alt w-5 text-center"></i>
                        <span>{{ t('logout') }}</span>
                    </a>
                </div>
            </nav>
        </div>
    </aside>
    {% endif %}
    
    <!-- Main Content -->
    <div class="{% if session.user_id %}main-content{% endif %}">
        {% if session.user_id %}
        <div class="topbar">
            <div class="flex items-center gap-4">
                <button id="sidebarToggle" class="md:hidden btn-secondary p-2">
                    <i class="fas fa-bars"></i>
                </button>
                <h2 class="text-xl font-semibold">{% block page_title %}{% endblock %}</h2>
            </div>
            
            <div class="flex items-center gap-4">
                <!-- Notifications -->
                <div class="relative">
                    <button id="notifBtn" class="relative p-2 rounded-xl hover:bg-white/5 transition-colors">
                        <i class="fas fa-bell"></i>
                        {% if unread_notifications > 0 %}
                        <span class="absolute top-0 right-0 w-5 h-5 bg-red-500 rounded-full text-xs flex items-center justify-center font-bold">
                            {{ unread_notifications }}
                        </span>
                        {% endif %}
                    </button>
                    <div id="notifDropdown" class="dropdown-menu">
                        <div class="p-3 border-b border-white/10 flex items-center justify-between">
                            <span class="font-semibold">{{ t('notifications') }}</span>
                            <button onclick="markAllRead()" class="text-xs opacity-60 hover:opacity-100">
                                {{ t('mark_all_read') }}
                            </button>
                        </div>
                        <div id="notifList" class="max-h-80 overflow-y-auto">
                            <div class="p-4 text-center opacity-50">{{ t('no_notifications') }}</div>
                        </div>
                    </div>
                </div>
                
                <!-- Language -->
                <div class="relative">
                    <button id="langBtn" class="flex items-center gap-2 p-2 rounded-xl hover:bg-white/5 transition-colors">
                        <span class="text-lg">{% if current_lang == 'ar' %}🇪🇬{% else %}🇺🇸{% endif %}</span>
                        <span class="hidden sm:inline">{{ available_languages[current_lang] }}</span>
                    </button>
                    <div id="langDropdown" class="dropdown-menu">
                        {% for code, name in available_languages.items() %}
                        <a href="#" onclick="changeLanguage('{{ code }}'); return false;" class="dropdown-item">
                            <span>{% if code == 'ar' %}🇪🇬{% else %}🇺🇸{% endif %}</span>
                            <span>{{ name }}</span>
                        </a>
                        {% endfor %}
                    </div>
                </div>
                
                <!-- Theme -->
                <div class="relative">
                    <button id="themeBtn" class="p-2 rounded-xl hover:bg-white/5 transition-colors">
                        <i class="fas fa-palette"></i>
                    </button>
                    <div id="themeDropdown" class="dropdown-menu">
                        {% for code, theme_data in available_themes.items() %}
                        <a href="#" onclick="changeTheme('{{ code }}'); return false;" class="dropdown-item {% if code == current_theme %}opacity-100{% else %}opacity-70{% endif %}">
                            <div class="w-4 h-4 rounded-full" style="background: {{ theme_data.accent }}"></div>
                            <span>{{ theme_data.name }}</span>
                        </a>
                        {% endfor %}
                    </div>
                </div>
                
                <!-- User -->
                <div class="flex items-center gap-3">
                    <div class="w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold"
                         style="background: linear-gradient(135deg, var(--accent), color-mix(in srgb, var(--accent) 70%, white)); color: white;">
                        {{ session.username[0]|upper }}
                    </div>
                    <div class="hidden sm:block">
                        <p class="text-sm font-medium">{{ session.username }}</p>
                        <p class="text-xs opacity-50">{{ t(session.role) }}</p>
                    </div>
                </div>
            </div>
        </div>
        {% endif %}
        
        <!-- Flash Messages -->
        {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        <div class="mb-4 space-y-2">
            {% for category, message in messages %}
            <div class="toast {{ category }}" onclick="this.remove()">
                <div class="flex items-center gap-2">
                    <i class="fas fa-{% if category == 'success' %}check-circle{% elif category == 'error' %}times-circle{% elif category == 'warning' %}exclamation-triangle{% else %}info-circle{% endif %}"></i>
                    <span>{{ message }}</span>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
        {% endwith %}
        
        {% block content %}{% endblock %}
    </div>
    
    <script>
        // Socket.IO Connection
        const socket = io();
        
        socket.on('connect', () => {
            console.log('Socket.IO connected');
        });
        
        socket.on('disconnect', () => {
            console.log('Socket.IO disconnected');
        });
        
        // Toast notifications
        function showToast(message, type = 'info') {
            const container = document.getElementById('toastContainer');
            const toast = document.createElement('div');
            toast.className = `toast ${type}`;
            toast.innerHTML = `
                <div class="flex items-center gap-2">
                    <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'times-circle' : type === 'warning' ? 'exclamation-triangle' : 'info-circle'}"></i>
                    <span>${message}</span>
                </div>
            `;
            container.appendChild(toast);
            
            setTimeout(() => {
                toast.classList.add('hiding');
                setTimeout(() => toast.remove(), 300);
            }, 5000);
        }
        
        // Dropdowns
        function toggleDropdown(btnId, menuId) {
            const btn = document.getElementById(btnId);
            const menu = document.getElementById(menuId);
            
            btn.addEventListener('click', (e) => {
                e.stopPropagation();
                menu.classList.toggle('active');
            });
            
            document.addEventListener('click', (e) => {
                if (!menu.contains(e.target) && e.target !== btn) {
                    menu.classList.remove('active');
                }
            });
        }
        
        {% if session.user_id %}
        toggleDropdown('notifBtn', 'notifDropdown');
        toggleDropdown('langBtn', 'langDropdown');
        toggleDropdown('themeBtn', 'themeDropdown');
        
        // Language change
        async function changeLanguage(lang) {
            try {
                const res = await fetch(`/api/language/${lang}`, { method: 'POST' });
                if (res.ok) {
                    window.location.reload();
                }
            } catch (e) {
                showToast('Error changing language', 'error');
            }
        }
        
        // Theme change
        async function changeTheme(theme) {
            try {
                const res = await fetch(`/api/theme/${theme}`, { method: 'POST' });
                if (res.ok) {
                    window.location.reload();
                }
            } catch (e) {
                showToast('Error changing theme', 'error');
            }
        }
        
        // Mark notifications as read
        async function markAllRead() {
            try {
                await fetch('/api/notifications/read-all', { method: 'POST' });
                document.getElementById('notifList').innerHTML = 
                    '<div class="p-4 text-center opacity-50">{{ t("no_notifications") }}</div>';
            } catch (e) {}
        }
        
        // Sidebar toggle
        document.getElementById('sidebarToggle')?.addEventListener('click', () => {
            document.getElementById('sidebar').classList.toggle('active');
        });
        {% endif %}
    </script>
    
    {% block extra_scripts %}{% endblock %}
</body>
</html>
''',
    'login.html': r'''<!DOCTYPE html>
<html lang="{{ current_lang }}" dir="{% if current_lang == 'ar' %}rtl{% else %}ltr{% endif %}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ t('login') }} - {{ app_name }}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #0f172a;
            font-family: 'Segoe UI', system-ui, sans-serif;
            overflow: hidden;
            position: relative;
        }
        
        /* Animated background */
        .bg-animation {
            position: absolute;
            top: 0;
            left: 0;
            right: 0;
            bottom: 0;
            overflow: hidden;
            z-index: 0;
        }
        
        .bg-animation .orb {
            position: absolute;
            border-radius: 50%;
            filter: blur(80px);
            opacity: 0.4;
            animation: float 20s infinite ease-in-out;
        }
        
        .bg-animation .orb:nth-child(1) {
            width: 400px;
            height: 400px;
            background: linear-gradient(135deg, #3b82f6, #8b5cf6);
            top: -100px;
            left: -100px;
            animation-delay: 0s;
        }
        
        .bg-animation .orb:nth-child(2) {
            width: 350px;
            height: 350px;
            background: linear-gradient(135deg, #06b6d4, #3b82f6);
            bottom: -100px;
            right: -100px;
            animation-delay: -5s;
            animation-duration: 25s;
        }
        
        .bg-animation .orb:nth-child(3) {
            width: 250px;
            height: 250px;
            background: linear-gradient(135deg, #8b5cf6, #ec4899);
            top: 50%;
            left: 50%;
            animation-delay: -10s;
            animation-duration: 30s;
        }
        
        @keyframes float {
            0%, 100% { transform: translate(0, 0) scale(1); }
            25% { transform: translate(50px, -30px) scale(1.1); }
            50% { transform: translate(-30px, 50px) scale(0.95); }
            75% { transform: translate(30px, 30px) scale(1.05); }
        }
        
        .login-card {
            background: rgba(30, 41, 59, 0.8);
            backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 24px;
            padding: 48px;
            width: 100%;
            max-width: 420px;
            position: relative;
            z-index: 1;
            box-shadow: 0 25px 80px rgba(0, 0, 0, 0.5);
        }
        
        .login-header {
            text-align: center;
            margin-bottom: 40px;
        }
        
        .logo-icon {
            width: 72px;
            height: 72px;
            background: linear-gradient(135deg, #3b82f6, #8b5cf6);
            border-radius: 20px;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px;
            box-shadow: 0 10px 40px rgba(59, 130, 246, 0.3);
            animation: pulse-glow 3s infinite;
        }
        
        @keyframes pulse-glow {
            0%, 100% { box-shadow: 0 10px 40px rgba(59, 130, 246, 0.3); }
            50% { box-shadow: 0 10px 60px rgba(59, 130, 246, 0.5); }
        }
        
        .login-header h1 {
            color: #e2e8f0;
            font-size: 28px;
            font-weight: 700;
            margin-bottom: 8px;
        }
        
        .login-header p {
            color: rgba(226, 232, 240, 0.6);
            font-size: 15px;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        .form-label {
            display: block;
            color: rgba(226, 232, 240, 0.8);
            font-size: 14px;
            font-weight: 500;
            margin-bottom: 8px;
        }
        
        .form-input {
            width: 100%;
            padding: 14px 18px;
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            color: #e2e8f0;
            font-size: 15px;
            transition: all 0.3s ease;
            outline: none;
        }
        
        .form-input:focus {
            border-color: #3b82f6;
            box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
        }
        
        .form-input::placeholder {
            color: rgba(226, 232, 240, 0.3);
        }
        
        .input-group {
            position: relative;
        }
        
        .input-icon {
            position: absolute;
            top: 50%;
            {% if current_lang == 'ar' %}right{% else %}left{% endif %}: 16px;
            transform: translateY(-50%);
            color: rgba(226, 232, 240, 0.4);
            font-size: 16px;
        }
        
        .input-group .form-input {
            {% if current_lang == 'ar' %}padding-right{% else %}padding-left{% endif %}: 44px;
        }
        
        .captcha-box {
            background: linear-gradient(135deg, rgba(59, 130, 246, 0.15), rgba(139, 92, 246, 0.15));
            border: 1px solid rgba(59, 130, 246, 0.3);
            border-radius: 12px;
            padding: 16px;
            text-align: center;
            margin-bottom: 20px;
        }
        
        .captcha-question {
            font-size: 22px;
            font-weight: 700;
            color: #e2e8f0;
            letter-spacing: 4px;
            font-family: 'Courier New', monospace;
        }
        
        .btn-login {
            width: 100%;
            padding: 16px;
            background: linear-gradient(135deg, #3b82f6, #8b5cf6);
            color: white;
            border: none;
            border-radius: 12px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            box-shadow: 0 4px 20px rgba(59, 130, 246, 0.3);
        }
        
        .btn-login:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(59, 130, 246, 0.4);
        }
        
        .btn-login:active {
            transform: translateY(0);
        }
        
        .alert {
            padding: 12px 16px;
            border-radius: 10px;
            margin-bottom: 20px;
            font-size: 14px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .alert-error {
            background: rgba(239, 68, 68, 0.15);
            border: 1px solid rgba(239, 68, 68, 0.3);
            color: #fca5a5;
        }
        
        .alert-success {
            background: rgba(34, 197, 94, 0.15);
            border: 1px solid rgba(34, 197, 94, 0.3);
            color: #86efac;
        }
        
        .footer-text {
            text-align: center;
            color: rgba(226, 232, 240, 0.35);
            font-size: 12px;
            margin-top: 32px;
        }
        
        @media (max-width: 480px) {
            .login-card {
                margin: 20px;
                padding: 32px 24px;
            }
        }
    </style>
</head>
<body>
    <div class="bg-animation">
        <div class="orb"></div>
        <div class="orb"></div>
        <div class="orb"></div>
    </div>
    
    <div class="login-card">
        <div class="login-header">
            <div class="logo-icon">
                <i class="fas fa-server text-2xl text-white"></i>
            </div>
            <h1>{{ app_name }}</h1>
            <p>{{ t('welcome') }} - {{ t('login') }}</p>
        </div>
        
        {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
        {% for category, message in messages %}
        <div class="alert alert-{{ category }}">
            <i class="fas fa-{% if category == 'success' %}check-circle{% else %}times-circle{% endif %}"></i>
            <span>{{ message }}</span>
        </div>
        {% endfor %}
        {% endif %}
        {% endwith %}
        
        <form method="POST" action="{{ url_for('login') }}">
            <div class="form-group">
                <label class="form-label">{{ t('username') }}</label>
                <div class="input-group">
                    <i class="fas fa-user input-icon"></i>
                    <input type="text" name="username" class="form-input" placeholder="admin" required autofocus>
                </div>
            </div>
            
            <div class="form-group">
                <label class="form-label">{{ t('password') }}</label>
                <div class="input-group">
                    <i class="fas fa-lock input-icon"></i>
                    <input type="password" name="password" class="form-input" placeholder="••••••••" required>
                </div>
            </div>
            
            <div class="form-group">
                <label class="form-label">{{ t('captcha') }}</label>
                <div class="captcha-box">
                    <span class="captcha-question">{{ captcha_question }} = ?</span>
                </div>
                <div class="input-group">
                    <i class="fas fa-shield-alt input-icon"></i>
                    <input type="text" name="captcha" class="form-input" placeholder="{{ t('captcha') }}" required autocomplete="off">
                </div>
            </div>
            
            <button type="submit" class="btn-login">
                <i class="fas fa-sign-in-alt" style="margin-right: 8px;"></i>
                {{ t('login') }}
            </button>
        </form>
        
        <p class="footer-text">
            NestPanel v{{ app_version }} - {{ t('all_rights_reserved') }}
        </p>
    </div>
</body>
</html>
''',
    'dashboard.html': r'''{% extends "base.html" %}

{% block title %}{{ t('dashboard') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('dashboard') }}{% endblock %}

{% block content %}
<div class="space-y-6">
    <!-- Stats Cards -->
    <div class="stats-grid">
        <div class="stat-card card">
            <div class="flex items-center justify-between">
                <div>
                    <p class="text-sm opacity-60 mb-1">{{ t('total_servers') }}</p>
                    <p class="text-3xl font-bold" id="statTotalServers">{{ db_stats.total_servers }}</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-blue-500/20 flex items-center justify-center">
                    <i class="fas fa-server text-blue-400 text-xl"></i>
                </div>
            </div>
            <div class="mt-3 text-sm">
                <span class="text-green-400"><i class="fas fa-circle text-xs mr-1"></i>{{ db_stats.running_servers }}</span>
                <span class="opacity-50"> {{ t('running') }}</span>
            </div>
        </div>
        
        <div class="stat-card card">
            <div class="flex items-center justify-between">
                <div>
                    <p class="text-sm opacity-60 mb-1">{{ t('total_users') }}</p>
                    <p class="text-3xl font-bold" id="statTotalUsers">{{ db_stats.total_users }}</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-purple-500/20 flex items-center justify-center">
                    <i class="fas fa-users text-purple-400 text-xl"></i>
                </div>
            </div>
            <div class="mt-3 text-sm">
                <span class="opacity-50">{{ t('all_rights_reserved') }}</span>
            </div>
        </div>
        
        <div class="stat-card card">
            <div class="flex items-center justify-between">
                <div>
                    <p class="text-sm opacity-60 mb-1">{{ t('cpu') }}</p>
                    <p class="text-3xl font-bold" id="statCPU">{{ "%.1f"|format(sys_stats.cpu) }}%</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-green-500/20 flex items-center justify-center">
                    <i class="fas fa-microchip text-green-400 text-xl"></i>
                </div>
            </div>
            <div class="mt-3 progress-bar">
                <div class="progress-fill bg-gradient-to-r from-green-500 to-green-400" id="barCPU" style="width: {{ sys_stats.cpu }}%"></div>
            </div>
        </div>
        
        <div class="stat-card card">
            <div class="flex items-center justify-between">
                <div>
                    <p class="text-sm opacity-60 mb-1">{{ t('ram') }}</p>
                    <p class="text-3xl font-bold" id="statRAM">{{ "%.0f"|format(sys_stats.ram_percent) }}%</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-orange-500/20 flex items-center justify-center">
                    <i class="fas fa-memory text-orange-400 text-xl"></i>
                </div>
            </div>
            <div class="mt-3 text-sm opacity-60" id="textRAM">
                {{ format_bytes(sys_stats.ram_used) }} / {{ format_bytes(sys_stats.ram_total) }}
            </div>
        </div>
        
        <div class="stat-card card">
            <div class="flex items-center justify-between">
                <div>
                    <p class="text-sm opacity-60 mb-1">{{ t('disk') }}</p>
                    <p class="text-3xl font-bold" id="statDisk">{{ sys_stats.disk_percent }}%</p>
                </div>
                <div class="w-12 h-12 rounded-xl bg-red-500/20 flex items-center justify-center">
                    <i class="fas fa-hdd text-red-400 text-xl"></i>
                </div>
            </div>
            <div class="mt-3 text-sm opacity-60" id="textDisk">
                {{ format_bytes(sys_stats.disk_used) }} / {{ format_bytes(sys_stats.disk_total) }}
            </div>
        </div>
    </div>
    
    <!-- Charts Row -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <!-- Server Status Chart -->
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-4">
                <i class="fas fa-chart-pie mr-2 opacity-60"></i>
                {{ t('status') }}
            </h3>
            <canvas id="serverChart" height="200"></canvas>
        </div>
        
        <!-- Resource Usage Chart -->
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-4">
                <i class="fas fa-chart-line mr-2 opacity-60"></i>
                {{ t('resource_usage') }}
            </h3>
            <canvas id="resourceChart" height="200"></canvas>
        </div>
    </div>
    
    <!-- Servers List -->
    <div class="card">
        <div class="p-6 border-b border-white/5 flex items-center justify-between">
            <h3 class="text-lg font-semibold">
                <i class="fas fa-server mr-2 opacity-60"></i>
                {{ t('servers') }}
            </h3>
            {% if session.role in ('owner', 'admin') %}
            <a href="{{ url_for('server_create') }}" class="btn-primary text-sm">
                <i class="fas fa-plus mr-1"></i> {{ t('create') }}
            </a>
            {% endif %}
        </div>
        
        <div class="overflow-x-auto">
            <table class="w-full">
                <thead>
                    <tr class="border-b border-white/5 text-left text-sm opacity-60">
                        <th class="p-4">{{ t('server_name') }}</th>
                        <th class="p-4">{{ t('status') }}</th>
                        <th class="p-4">{{ t('runtime') }}</th>
                        <th class="p-4">{{ t('owner') }}</th>
                        <th class="p-4">{{ t('port') }}</th>
                        <th class="p-4">{{ t('actions') }}</th>
                    </tr>
                </thead>
                <tbody>
                    {% for server in servers %}
                    <tr class="border-b border-white/5 hover:bg-white/5 transition-colors">
                        <td class="p-4">
                            <a href="{{ url_for('server_view', server_id=server.id) }}" class="font-medium hover:text-blue-400 transition-colors">
                                {{ server.name }}
                            </a>
                        </td>
                        <td class="p-4">
                            <span class="status-dot status-{{ server.status }}"></span>
                            <span class="text-sm ml-1">{{ t(server.status) }}</span>
                        </td>
                        <td class="p-4">
                            {% set rt = runtimes[server.runtime] %}
                            <span class="flex items-center gap-2">
                                <i class="fab fa-{{ 'python' if server.runtime == 'python' else 'php' if server.runtime == 'php' else 'node-js' }}"></i>
                                {{ rt.name }}
                            </span>
                        </td>
                        <td class="p-4 text-sm opacity-60">{{ server.owner_name or 'N/A' }}</td>
                        <td class="p-4 text-sm font-mono">{{ server.port }}</td>
                        <td class="p-4">
                            <div class="flex items-center gap-1">
                                <a href="{{ url_for('server_view', server_id=server.id) }}" 
                                   class="p-2 rounded-lg hover:bg-white/10 transition-colors" title="{{ t('console') }}">
                                    <i class="fas fa-terminal text-blue-400"></i>
                                </a>
                                <a href="{{ url_for('server_files', server_id=server.id) }}" 
                                   class="p-2 rounded-lg hover:bg-white/10 transition-colors" title="{{ t('files') }}">
                                    <i class="fas fa-folder text-yellow-400"></i>
                                </a>
                            </div>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="6" class="p-8 text-center opacity-50">
                            <i class="fas fa-inbox text-4xl mb-3"></i>
                            <p>{{ t('no_servers') }}</p>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <!-- Recent Activity -->
    <div class="card">
        <div class="p-6 border-b border-white/5">
            <h3 class="text-lg font-semibold">
                <i class="fas fa-clock mr-2 opacity-60"></i>
                {{ t('recent_activity') }}
            </h3>
        </div>
        <div class="p-6">
            {% for activity in activities[:10] %}
            <div class="activity-item">
                <div class="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                    <i class="fas fa-{% if 'login' in activity.action %}sign-in-alt{% elif 'server' in activity.action %}server{% elif 'file' in activity.action %}file{% elif 'user' in activity.action %}user{% else %}cog{% endif %} text-blue-400 text-xs"></i>
                </div>
                <div class="flex-1 min-w-0">
                    <p class="text-sm font-medium">{{ activity.action }}</p>
                    <p class="text-xs opacity-50">{{ activity.details or '' }}</p>
                </div>
                <span class="text-xs opacity-40">{{ activity.created_at|time_ago }}</span>
            </div>
            {% else %}
            <p class="text-center opacity-50 py-4">{{ t('no_data') }}</p>
            {% endfor %}
        </div>
    </div>
</div>

<script>
    // Server Status Chart
    const serverCtx = document.getElementById('serverChart').getContext('2d');
    const runningCount = {{ db_stats.running_servers }};
    const totalCount = {{ db_stats.total_servers }};
    const stoppedCount = totalCount - runningCount;
    
    new Chart(serverCtx, {
        type: 'doughnut',
        data: {
            labels: ['{{ t("running") }}', '{{ t("stopped") }}'],
            datasets: [{
                data: [runningCount, stoppedCount],
                backgroundColor: ['#22c55e', '#6b7280'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: 'rgba(255,255,255,0.7)', padding: 20 }
                }
            },
            cutout: '70%'
        }
    });
    
    // Resource Usage Chart
    const resourceCtx = document.getElementById('resourceChart').getContext('2d');
    new Chart(resourceCtx, {
        type: 'line',
        data: {
            labels: Array(10).fill('').map((_, i) => `-${10-i}s`),
            datasets: [
                {
                    label: 'CPU %',
                    data: Array(10).fill({{ sys_stats.cpu }}),
                    borderColor: '#22c55e',
                    backgroundColor: 'rgba(34, 197, 94, 0.1)',
                    fill: true,
                    tension: 0.4
                },
                {
                    label: 'RAM %',
                    data: Array(10).fill({{ sys_stats.ram_percent }}),
                    borderColor: '#f97316',
                    backgroundColor: 'rgba(249, 115, 22, 0.1)',
                    fill: true,
                    tension: 0.4
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: { color: 'rgba(255,255,255,0.7)', padding: 20 }
                }
            },
            scales: {
                x: {
                    ticks: { color: 'rgba(255,255,255,0.4)' },
                    grid: { color: 'rgba(255,255,255,0.05)' }
                },
                y: {
                    ticks: { color: 'rgba(255,255,255,0.4)' },
                    grid: { color: 'rgba(255,255,255,0.05)' },
                    max: 100
                }
            }
        }
    });
    
    // Real-time stats updates
    socket.on('stats_update', (data) => {
        if (data.system) {
            document.getElementById('statCPU').textContent = data.system.cpu.toFixed(1) + '%';
            document.getElementById('barCPU').style.width = data.system.cpu + '%';
            document.getElementById('statRAM').textContent = data.system.ram_percent.toFixed(0) + '%';
        }
    });
    
    // Request stats every 5 seconds
    setInterval(() => {
        socket.emit('request_stats');
    }, 5000);
</script>
{% endblock %}
''',
    'servers.html': r'''{% extends "base.html" %}

{% block title %}{{ t('servers') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('servers') }}{% endblock %}

{% block content %}
<div class="space-y-6">
    <div class="flex items-center justify-between">
        <div></div>
        {% if session.role in ('owner', 'admin') %}
        <a href="{{ url_for('server_create') }}" class="btn-primary">
            <i class="fas fa-plus mr-2"></i>{{ t('create_server') }}
        </a>
        {% endif %}
    </div>
    
    <div class="card overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full">
                <thead>
                    <tr class="border-b border-white/5 text-left text-sm opacity-60 bg-white/[0.02]">
                        <th class="p-4">{{ t('server_name') }}</th>
                        <th class="p-4">{{ t('status') }}</th>
                        <th class="p-4">{{ t('runtime') }}</th>
                        <th class="p-4">{{ t('owner') }}</th>
                        <th class="p-4">{{ t('ram') }}</th>
                        <th class="p-4">{{ t('cpu') }}</th>
                        <th class="p-4">{{ t('port') }}</th>
                        <th class="p-4">{{ t('actions') }}</th>
                    </tr>
                </thead>
                <tbody>
                    {% for server in servers %}
                    <tr class="border-b border-white/5 hover:bg-white/[0.03] transition-colors" id="server-row-{{ server.id }}">
                        <td class="p-4">
                            <a href="{{ url_for('server_view', server_id=server.id) }}" class="font-medium hover:text-blue-400 transition-colors">
                                {{ server.name }}
                            </a>
                        </td>
                        <td class="p-4">
                            <span class="status-dot status-{{ server.status }}"></span>
                            <span class="text-sm ml-1" id="status-text-{{ server.id }}">{{ t(server.status) }}</span>
                        </td>
                        <td class="p-4">
                            <span class="flex items-center gap-2 text-sm">
                                <i class="fab fa-{% if server.runtime == 'python' %}python text-blue-400{% elif server.runtime == 'php' %}php text-purple-400{% else %}node-js text-green-400{% endif %}"></i>
                                {{ runtimes[server.runtime].name }}
                            </span>
                        </td>
                        <td class="p-4 text-sm opacity-60">{{ server.owner_name or 'N/A' }}</td>
                        <td class="p-4 text-sm">{{ server.ram }} MB</td>
                        <td class="p-4 text-sm">{{ server.cpu }}%</td>
                        <td class="p-4 text-sm font-mono">{{ server.port }}</td>
                        <td class="p-4">
                            <div class="flex items-center gap-1">
                                <button onclick="serverAction({{ server.id }}, 'start')" 
                                        class="p-2 rounded-lg hover:bg-green-500/20 transition-colors text-green-400" title="{{ t('start') }}">
                                    <i class="fas fa-play"></i>
                                </button>
                                <button onclick="serverAction({{ server.id }}, 'stop')" 
                                        class="p-2 rounded-lg hover:bg-red-500/20 transition-colors text-red-400" title="{{ t('stop') }}">
                                    <i class="fas fa-stop"></i>
                                </button>
                                <button onclick="serverAction({{ server.id }}, 'restart')" 
                                        class="p-2 rounded-lg hover:bg-yellow-500/20 transition-colors text-yellow-400" title="{{ t('restart') }}">
                                    <i class="fas fa-redo"></i>
                                </button>
                                <a href="{{ url_for('server_view', server_id=server.id) }}" 
                                   class="p-2 rounded-lg hover:bg-blue-500/20 transition-colors text-blue-400" title="{{ t('console') }}">
                                    <i class="fas fa-terminal"></i>
                                </a>
                                <a href="{{ url_for('server_files', server_id=server.id) }}" 
                                   class="p-2 rounded-lg hover:bg-yellow-500/20 transition-colors text-yellow-400" title="{{ t('files') }}">
                                    <i class="fas fa-folder"></i>
                                </a>
                            </div>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="8" class="p-12 text-center">
                            <div class="opacity-50">
                                <i class="fas fa-server text-5xl mb-4"></i>
                                <p class="text-lg">{{ t('no_servers') }}</p>
                                {% if session.role in ('owner', 'admin') %}
                                <a href="{{ url_for('server_create') }}" class="btn-primary mt-4 inline-block">
                                    <i class="fas fa-plus mr-2"></i>{{ t('create_first_server') }}
                                </a>
                                {% endif %}
                            </div>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>

<script>
async function serverAction(serverId, action) {
    try {
        const res = await fetch(`/api/server/${serverId}/${action}`, { method: 'POST' });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast(`Server ${action}ed`, 'success');
            // Refresh status
            setTimeout(() => location.reload(), 1000);
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

// Listen for status changes
socket.on('status_change', (data) => {
    const row = document.getElementById(`server-row-${data.server_id}`);
    if (row) {
        const dot = row.querySelector('.status-dot');
        const text = document.getElementById(`status-text-${data.server_id}`);
        if (dot) {
            dot.className = `status-dot status-${data.status}`;
        }
        if (text) {
            text.textContent = data.status.charAt(0).toUpperCase() + data.status.slice(1);
        }
    }
});
</script>
{% endblock %}
''',
    'server_view.html': r'''{% extends "base.html" %}

{% block title %}{{ server.name }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ server.name }}{% endblock %}

{% block content %}
<div class="space-y-6" data-server-id="{{ server.id }}">
    <!-- Server Header -->
    <div class="card p-6">
        <div class="flex flex-wrap items-center justify-between gap-4">
            <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-xl flex items-center justify-center" 
                     style="background: {{ runtimes[server.runtime].color }}22;">
                    <i class="{{ runtimes[server.runtime].icon }} text-xl" style="color: {{ runtimes[server.runtime].color }};"></i>
                </div>
                <div>
                    <h2 class="text-xl font-bold">{{ server.name }}</h2>
                    <div class="flex items-center gap-3 text-sm opacity-60">
                        <span><span class="status-dot status-{{ server.status }}"></span> {{ t(server.status) }}</span>
                        <span>{{ runtimes[server.runtime].name }}</span>
                        <span class="font-mono">Port {{ server.port }}</span>
                    </div>
                </div>
            </div>
            
            <div class="flex items-center gap-2 flex-wrap">
                <button onclick="serverAction('start')" class="btn-primary bg-green-600 hover:bg-green-700">
                    <i class="fas fa-play mr-1"></i> {{ t('start') }}
                </button>
                <button onclick="serverAction('stop')" class="btn-danger">
                    <i class="fas fa-stop mr-1"></i> {{ t('stop') }}
                </button>
                <button onclick="serverAction('restart')" class="btn-primary bg-yellow-600 hover:bg-yellow-700">
                    <i class="fas fa-redo mr-1"></i> {{ t('restart') }}
                </button>
                <button onclick="serverAction('kill')" class="btn-danger bg-red-800 hover:bg-red-900">
                    <i class="fas fa-skull mr-1"></i> {{ t('kill') }}
                </button>
                <a href="{{ url_for('server_edit', server_id=server.id) }}" class="btn-secondary">
                    <i class="fas fa-edit mr-1"></i> {{ t('edit') }}
                </a>
            </div>
        </div>
    </div>
    
    <!-- Tabs -->
    <div class="flex gap-1 overflow-x-auto pb-2 border-b border-white/10">
        <button onclick="showTab('console')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors active" data-tab="console">
            <i class="fas fa-terminal mr-2"></i>{{ t('console') }}
        </button>
        <button onclick="showTab('files')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="files">
            <i class="fas fa-folder mr-2"></i>{{ t('files') }}
        </button>
        <button onclick="showTab('startup')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="startup">
            <i class="fas fa-rocket mr-2"></i>{{ t('startup') }}
        </button>
        <button onclick="showTab('databases')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="databases">
            <i class="fas fa-database mr-2"></i>{{ t('databases') }}
        </button>
        <button onclick="showTab('schedules')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="schedules">
            <i class="fas fa-clock mr-2"></i>{{ t('schedules') }}
        </button>
        <button onclick="showTab('backups')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="backups">
            <i class="fas fa-archive mr-2"></i>{{ t('backups') }}
        </button>
        <button onclick="showTab('network')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="network">
            <i class="fas fa-network-wired mr-2"></i>{{ t('network') }}
        </button>
        <button onclick="showTab('activity')" class="tab-btn px-5 py-2.5 rounded-t-lg text-sm font-medium transition-colors opacity-50 hover:opacity-100" data-tab="activity">
            <i class="fas fa-history mr-2"></i>{{ t('activity') }}
        </button>
    </div>
    
    <!-- Console Tab -->
    <div id="tab-console" class="tab-content">
        <div class="card p-4">
            <div class="flex items-center justify-between mb-4">
                <div class="flex items-center gap-4">
                    <h3 class="font-semibold">{{ t('console_output') }}</h3>
                    <label class="flex items-center gap-2 text-sm opacity-60 cursor-pointer">
                        <input type="checkbox" id="autoScroll" checked class="rounded">
                        {{ t('auto_scroll') }}
                    </label>
                </div>
                <div class="flex items-center gap-2">
                    <button onclick="clearConsole()" class="btn-secondary text-sm">
                        <i class="fas fa-trash mr-1"></i> {{ t('clear_console') }}
                    </button>
                </div>
            </div>
            
            <div id="consoleOutput" class="console-output text-sm">
                <div class="text-gray-500">{{ t('type_command') }}</div>
            </div>
            
            <div class="mt-4 flex gap-2">
                <input type="text" id="consoleInput" class="console-input flex-1" 
                       placeholder="{{ t('type_command') }}" onkeydown="handleConsoleKey(event)">
                <button onclick="sendCommand()" class="btn-primary px-6">
                    <i class="fas fa-paper-plane"></i>
                </button>
            </div>
        </div>
    </div>
    
    <!-- Files Tab -->
    <div id="tab-files" class="tab-content" style="display:none;">
        <div class="card p-4">
            <div class="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div class="flex items-center gap-2">
                    <a href="{{ url_for('server_files', server_id=server.id) }}" class="btn-primary text-sm" target="_blank">
                        <i class="fas fa-folder-open mr-1"></i> {{ t('open') }} {{ t('files') }}
                    </a>
                </div>
            </div>
            <p class="opacity-50 text-center py-8">{{ t('open') }} <a href="{{ url_for('server_files', server_id=server.id) }}" class="text-blue-400 hover:underline">{{ t('files') }}</a> {{ t('manager') }}</p>
        </div>
    </div>
    
    <!-- Startup Tab -->
    <div id="tab-startup" class="tab-content" style="display:none;">
        <div class="card p-6">
            <h3 class="font-semibold mb-4">{{ t('startup') }}</h3>
            
            <div class="space-y-4">
                <div>
                    <label class="block text-sm opacity-60 mb-2">{{ t('runtime') }}</label>
                    <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                        <i class="{{ runtimes[server.runtime].icon }} text-2xl" style="color: {{ runtimes[server.runtime].color }};"></i>
                        <div>
                            <p class="font-medium">{{ runtimes[server.runtime].name }}</p>
                            <p class="text-xs opacity-50">{{ server.runtime }}</p>
                        </div>
                    </div>
                </div>
                
                <div>
                    <label class="block text-sm opacity-60 mb-2">{{ t('startup_cmd') }}</label>
                    <pre class="p-3 rounded-lg bg-black/50 text-sm font-mono overflow-x-auto">{{ server.startup_cmd or runtimes[server.runtime].default_cmd }}</pre>
                </div>
                
                <div>
                    <label class="block text-sm opacity-60 mb-2">{{ t('env_vars') }}</label>
                    <pre class="p-3 rounded-lg bg-black/50 text-sm font-mono overflow-x-auto">{{ server.env_vars or '{}' }}</pre>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Databases Tab -->
    <div id="tab-databases" class="tab-content" style="display:none;">
        <div class="card p-4">
            <div class="flex items-center justify-between mb-4">
                <h3 class="font-semibold">{{ t('databases') }}</h3>
                <button onclick="createDatabase()" class="btn-primary text-sm">
                    <i class="fas fa-plus mr-1"></i> {{ t('create') }}
                </button>
            </div>
            
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead>
                        <tr class="border-b border-white/5 text-left text-sm opacity-60">
                            <th class="p-3">{{ t('name') }}</th>
                            <th class="p-3">{{ t('type') }}</th>
                            <th class="p-3">{{ t('size') }}</th>
                            <th class="p-3">{{ t('created_at') }}</th>
                            <th class="p-3">{{ t('actions') }}</th>
                        </tr>
                    </thead>
                    <tbody id="databasesList">
                        {% for db_item in databases %}
                        <tr class="border-b border-white/5">
                            <td class="p-3 font-mono text-sm">{{ db_item.name }}</td>
                            <td class="p-3 text-sm">{{ db_item.db_type }}</td>
                            <td class="p-3 text-sm">{{ format_bytes(db_item.size) }}</td>
                            <td class="p-3 text-sm opacity-60">{{ db_item.created_at|format_datetime }}</td>
                            <td class="p-3">
                                <button onclick="deleteDatabase({{ db_item.id }})" class="text-red-400 hover:text-red-300 p-1">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="5" class="p-8 text-center opacity-50">{{ t('no_data') }}</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <!-- Schedules Tab -->
    <div id="tab-schedules" class="tab-content" style="display:none;">
        <div class="card p-4">
            <div class="flex items-center justify-between mb-4">
                <h3 class="font-semibold">{{ t('schedules') }}</h3>
                <button onclick="showScheduleModal()" class="btn-primary text-sm">
                    <i class="fas fa-plus mr-1"></i> {{ t('create') }}
                </button>
            </div>
            
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead>
                        <tr class="border-b border-white/5 text-left text-sm opacity-60">
                            <th class="p-3">{{ t('name') }}</th>
                            <th class="p-3">Cron</th>
                            <th class="p-3">{{ t('action') }}</th>
                            <th class="p-3">{{ t('status') }}</th>
                            <th class="p-3">{{ t('actions') }}</th>
                        </tr>
                    </thead>
                    <tbody id="schedulesList">
                        {% for sch in schedules %}
                        <tr class="border-b border-white/5" id="schedule-{{ sch.id }}">
                            <td class="p-3 text-sm font-medium">{{ sch.name }}</td>
                            <td class="p-3 text-sm font-mono opacity-60">{{ sch.cron_expression }}</td>
                            <td class="p-3 text-sm">{{ sch.action }}</td>
                            <td class="p-3">
                                <span class="px-2 py-1 rounded text-xs {% if sch.is_enabled %}bg-green-500/20 text-green-400{% else %}bg-gray-500/20 text-gray-400{% endif %}">
                                    {{ t('enabled') if sch.is_enabled else t('disabled') }}
                                </span>
                            </td>
                            <td class="p-3">
                                <button onclick="deleteSchedule({{ sch.id }})" class="text-red-400 hover:text-red-300 p-1">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="5" class="p-8 text-center opacity-50">{{ t('no_data') }}</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <!-- Backups Tab -->
    <div id="tab-backups" class="tab-content" style="display:none;">
        <div class="card p-4">
            <div class="flex items-center justify-between mb-4">
                <h3 class="font-semibold">{{ t('backups') }}</h3>
                <button onclick="createBackup()" class="btn-primary text-sm">
                    <i class="fas fa-plus mr-1"></i> {{ t('create_backup') }}
                </button>
            </div>
            
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead>
                        <tr class="border-b border-white/5 text-left text-sm opacity-60">
                            <th class="p-3">{{ t('name') }}</th>
                            <th class="p-3">{{ t('size') }}</th>
                            <th class="p-3">{{ t('created_at') }}</th>
                            <th class="p-3">{{ t('actions') }}</th>
                        </tr>
                    </thead>
                    <tbody id="backupsList">
                        {% for backup in backups %}
                        <tr class="border-b border-white/5" id="backup-{{ backup.id }}">
                            <td class="p-3 text-sm font-medium">{{ backup.name }}</td>
                            <td class="p-3 text-sm">{{ format_bytes(backup.size) }}</td>
                            <td class="p-3 text-sm opacity-60">{{ backup.created_at|format_datetime }}</td>
                            <td class="p-3 flex gap-1">
                                <button onclick="restoreBackup({{ backup.id }})" class="text-blue-400 hover:text-blue-300 p-1" title="{{ t('restore') }}">
                                    <i class="fas fa-undo"></i>
                                </button>
                                <a href="/api/server/{{ server.id }}/backups/{{ backup.id }}/download" class="text-green-400 hover:text-green-300 p-1" title="{{ t('download') }}">
                                    <i class="fas fa-download"></i>
                                </a>
                                <button onclick="deleteBackup({{ backup.id }})" class="text-red-400 hover:text-red-300 p-1" title="{{ t('delete') }}">
                                    <i class="fas fa-trash"></i>
                                </button>
                            </td>
                        </tr>
                        {% else %}
                        <tr><td colspan="4" class="p-8 text-center opacity-50">{{ t('no_data') }}</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>
    
    <!-- Network Tab -->
    <div id="tab-network" class="tab-content" style="display:none;">
        <div class="card p-6">
            <h3 class="font-semibold mb-4">{{ t('network') }}</h3>
            
            <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="p-4 rounded-xl bg-white/5">
                    <p class="text-sm opacity-60 mb-1">{{ t('ip_address') }}</p>
                    <p class="text-lg font-mono">127.0.0.1</p>
                </div>
                <div class="p-4 rounded-xl bg-white/5">
                    <p class="text-sm opacity-60 mb-1">{{ t('port') }}</p>
                    <p class="text-lg font-mono">{{ server.port }}</p>
                </div>
                <div class="p-4 rounded-xl bg-white/5">
                    <p class="text-sm opacity-60 mb-1">Ping</p>
                    <p class="text-lg">~1ms</p>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Activity Tab -->
    <div id="tab-activity" class="tab-content" style="display:none;">
        <div class="card p-6">
            <h3 class="font-semibold mb-4">{{ t('activity') }}</h3>
            
            {% for activity in activities %}
            <div class="activity-item">
                <div class="w-8 h-8 rounded-full bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                    <i class="fas fa-circle text-blue-400 text-xs"></i>
                </div>
                <div class="flex-1">
                    <p class="text-sm">{{ activity.action }}</p>
                    <p class="text-xs opacity-50">{{ activity.details or '' }}</p>
                </div>
                <span class="text-xs opacity-40">{{ activity.created_at|time_ago }}</span>
            </div>
            {% else %}
            <p class="text-center opacity-50 py-4">{{ t('no_data') }}</p>
            {% endfor %}
        </div>
    </div>
</div>

<!-- Schedule Modal -->
<div class="modal" id="scheduleModal">
    <div class="modal-content">
        <h3 class="text-lg font-semibold mb-4">{{ t('create') }} {{ t('schedules') }}</h3>
        <div class="space-y-4">
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('name') }}</label>
                <input type="text" id="schName" class="form-input w-full" placeholder="Daily Restart">
            </div>
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('cron_expression') }}</label>
                <input type="text" id="schCron" class="form-input w-full font-mono" placeholder="0 0 * * *">
            </div>
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('action') }}</label>
                <select id="schAction" class="form-input w-full">
                    <option value="restart">{{ t('restart') }}</option>
                    <option value="start">{{ t('start') }}</option>
                    <option value="stop">{{ t('stop') }}</option>
                    <option value="backup">{{ t('create_backup') }}</option>
                </select>
            </div>
            <div class="flex gap-2 justify-end mt-6">
                <button onclick="hideModal('scheduleModal')" class="btn-secondary">{{ t('cancel') }}</button>
                <button onclick="saveSchedule()" class="btn-primary">{{ t('save') }}</button>
            </div>
        </div>
    </div>
</div>

<script>
const serverId = {{ server.id }};

// Join server room
socket.emit('join_server', { server_id: serverId });

// Console handling
socket.on('console_output', (data) => {
    if (data.server_id === serverId) {
        appendToConsole(data.line);
    }
});

socket.on('status_change', (data) => {
    if (data.server_id === serverId) {
        location.reload();
    }
});

function appendToConsole(line) {
    const output = document.getElementById('consoleOutput');
    const div = document.createElement('div');
    div.className = 'py-0.5';
    
    // ANSI color support
    let styled = line
        .replace(/\\x1b\\[32m/g, '<span class="text-green-400">')
        .replace(/\\x1b\\[31m/g, '<span class="text-red-400">')
        .replace(/\\x1b\\[33m/g, '<span class="text-yellow-400">')
        .replace(/\\x1b\\[34m/g, '<span class="text-blue-400">')
        .replace(/\\x1b\\[36m/g, '<span class="text-cyan-400">')
        .replace(/\\x1b\\[0m/g, '</span>');
    
    div.innerHTML = styled;
    output.appendChild(div);
    
    if (document.getElementById('autoScroll').checked) {
        output.scrollTop = output.scrollHeight;
    }
}

function handleConsoleKey(e) {
    if (e.key === 'Enter') sendCommand();
}

function sendCommand() {
    const input = document.getElementById('consoleInput');
    const cmd = input.value.trim();
    if (!cmd) return;
    
    socket.emit('console_command', { server_id: serverId, command: cmd });
    appendToConsole('>>> ' + cmd);
    input.value = '';
}

function clearConsole() {
    document.getElementById('consoleOutput').innerHTML = '<div class="text-gray-500">Console cleared</div>';
}

async function serverAction(action) {
    try {
        const res = await fetch(`/api/server/${serverId}/${action}`, { method: 'POST' });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast(`${action}: ${data.status}`, 'success');
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

// Tab switching
function showTab(tab) {
    document.querySelectorAll('.tab-content').forEach(el => el.style.display = 'none');
    document.getElementById(`tab-${tab}`).style.display = 'block';
    
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
        btn.classList.add('opacity-50');
    });
    const activeBtn = document.querySelector(`[data-tab="${tab}"]`);
    if (activeBtn) {
        activeBtn.classList.add('active');
        activeBtn.classList.remove('opacity-50');
    }
}

// Modal functions
function showModal(id) {
    document.getElementById(id).classList.add('active');
}

function hideModal(id) {
    document.getElementById(id).classList.remove('active');
}

function showScheduleModal() {
    showModal('scheduleModal');
}

async function saveSchedule() {
    const name = document.getElementById('schName').value;
    const cron = document.getElementById('schCron').value;
    const action = document.getElementById('schAction').value;
    
    if (!name || !cron) {
        showToast('Name and cron are required', 'error');
        return;
    }
    
    try {
        const res = await fetch(`/api/server/${serverId}/schedules`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, cron_expression: cron, action })
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast('Schedule created', 'success');
            hideModal('scheduleModal');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function deleteSchedule(id) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    try {
        const res = await fetch(`/api/server/${serverId}/schedules/${id}`, { method: 'DELETE' });
        if (res.ok) {
            showToast('Schedule deleted', 'success');
            document.getElementById(`schedule-${id}`)?.remove();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function createDatabase() {
    const name = prompt('Database name:');
    if (!name) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/databases`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name })
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast('Database created', 'success');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function deleteDatabase(id) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    try {
        const res = await fetch(`/api/server/${serverId}/databases/${id}/delete`, { method: 'POST' });
        if (res.ok) {
            showToast('Database deleted', 'success');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function createBackup() {
    try {
        const res = await fetch(`/api/server/${serverId}/backups`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({})
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast('Backup created: ' + data.name, 'success');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function restoreBackup(id) {
    if (!confirm('{{ t("confirm") }} {{ t("restore") }}? This will replace current files.')) return;
    try {
        const res = await fetch(`/api/server/${serverId}/backups/${id}/restore`, { method: 'POST' });
        if (res.ok) {
            showToast('Backup restored', 'success');
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function deleteBackup(id) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    try {
        const res = await fetch(`/api/server/${serverId}/backups/${id}/delete`, { method: 'POST' });
        if (res.ok) {
            showToast('Backup deleted', 'success');
            document.getElementById(`backup-${id}`)?.remove();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

window.addEventListener('beforeunload', () => {
    socket.emit('leave_server', { server_id: serverId });
});
</script>

<style>
.tab-btn.active {
    background: rgba(255,255,255,0.08);
    opacity: 1 !important;
    color: var(--accent);
}

.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}
</style>
{% endblock %}
''',
    'server_form.html': r'''{% extends "base.html" %}

{% block title %}{% if server %}{{ t('edit_server') }}{% else %}{{ t('create_server') }}{% endif %} - {{ app_name }}{% endblock %}
{% block page_title %}{% if server %}{{ t('edit_server') }}{% else %}{{ t('create_server') }}{% endif %}{% endblock %}

{% block content %}
<div class="max-w-3xl mx-auto">
    <div class="card p-6">
        <form method="POST" action="{% if server %}{{ url_for('server_edit', server_id=server.id) }}{% else %}{{ url_for('server_create') }}{% endif %}">
            <div class="space-y-6">
                <!-- Basic Info -->
                <div>
                    <h3 class="text-lg font-semibold mb-4 pb-2 border-b border-white/10">
                        <i class="fas fa-info-circle mr-2 opacity-60"></i>{{ t('server_info') }}
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('server_name') }} *</label>
                            <input type="text" name="name" class="form-input w-full" 
                                   value="{{ server.name if server else '' }}" required
                                   placeholder="My Python Server">
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('owner') }} *</label>
                            <select name="owner_id" class="form-input w-full" required>
                                {% for u in users %}
                                <option value="{{ u.id }}" {% if server and server.owner_id == u.id %}selected{% endif %}>
                                    {{ u.username }} ({{ u.role }})
                                </option>
                                {% endfor %}
                            </select>
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('runtime') }} *</label>
                            <select name="runtime" class="form-input w-full" required {% if server %}disabled{% endif %}>
                                {% for key, rt in runtimes.items() %}
                                <option value="{{ key }}" {% if server and server.runtime == key %}selected{% endif %}>
                                    {{ rt.name }}
                                </option>
                                {% endfor %}
                            </select>
                            {% if server %}<input type="hidden" name="runtime" value="{{ server.runtime }}">{% endif %}
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('port') }} *</label>
                            <input type="number" name="port" class="form-input w-full font-mono" 
                                   value="{{ server.port if server else '8000' }}" required
                                   min="1024" max="65535" {% if server %}readonly{% endif %}>
                        </div>
                    </div>
                </div>
                
                <!-- Resources -->
                <div>
                    <h3 class="text-lg font-semibold mb-4 pb-2 border-b border-white/10">
                        <i class="fas fa-sliders-h mr-2 opacity-60"></i>{{ t('limits') }}
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('ram') }} (MB)</label>
                            <input type="number" name="ram" class="form-input w-full" 
                                   value="{{ server.ram if server else '512' }}" min="64">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('cpu') }} (%)</label>
                            <input type="number" name="cpu" class="form-input w-full" 
                                   value="{{ server.cpu if server else '50' }}" min="1" max="100">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('disk') }} (MB)</label>
                            <input type="number" name="disk" class="form-input w-full" 
                                   value="{{ server.disk if server else '1024' }}" min="100">
                        </div>
                    </div>
                </div>
                
                <!-- Startup -->
                <div>
                    <h3 class="text-lg font-semibold mb-4 pb-2 border-b border-white/10">
                        <i class="fas fa-rocket mr-2 opacity-60"></i>{{ t('startup') }}
                    </h3>
                    
                    <div class="space-y-4">
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('startup_cmd') }}</label>
                            <input type="text" name="startup_cmd" class="form-input w-full font-mono text-sm" 
                                   value="{{ server.startup_cmd if server else '' }}"
                                   placeholder="python {main_file}">
                            <p class="text-xs opacity-40 mt-1">Leave empty for default command</p>
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('env_vars') }} (JSON)</label>
                            <textarea name="env_vars" class="form-input w-full font-mono text-sm" rows="3"
                                      placeholder='{"KEY": "value"}'>{{ server.env_vars if server else '{}' }}</textarea>
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('description') }}</label>
                            <textarea name="description" class="form-input w-full" rows="2"
                                      placeholder="Server description...">{{ server.description if server else '' }}</textarea>
                        </div>
                    </div>
                </div>
                
                <!-- Actions -->
                <div class="flex items-center justify-end gap-3 pt-4 border-t border-white/10">
                    <a href="{{ url_for('servers_list') }}" class="btn-secondary">{{ t('cancel') }}</a>
                    <button type="submit" class="btn-primary">
                        <i class="fas fa-save mr-2"></i>{{ t('save') }}
                    </button>
                </div>
            </div>
        </form>
    </div>
</div>

<style>
.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}

.form-input::placeholder {
    color: rgba(255, 255, 255, 0.3);
}
</style>
{% endblock %}
''',
    'files.html': r'''{% extends "base.html" %}

{% block title %}{{ t('files') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('files') }}{% endblock %}

{% block content %}
<div class="space-y-4">
    <!-- Breadcrumb & Actions -->
    <div class="card p-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
            <!-- Breadcrumb -->
            <div class="flex items-center gap-2 flex-wrap text-sm">
                <a href="{{ url_for('server_files', server_id=server_id) }}" class="breadcrumb-item hover:opacity-100">
                    <i class="fas fa-home"></i> {{ t('root_directory') }}
                </a>
                {% if current_path %}
                {% set parts = current_path.split('/') %}
                {% set accumulated = '' %}
                {% for part in parts %}
                {% if part %}
                {% set accumulated = accumulated + '/' + part if accumulated else part %}
                <i class="fas fa-chevron-right text-xs opacity-30"></i>
                <a href="{{ url_for('server_files', server_id=server_id, path=accumulated) }}" class="breadcrumb-item">
                    {{ part }}
                </a>
                {% endif %}
                {% endfor %}
                {% endif %}
            </div>
            
            <!-- Actions -->
            <div class="flex items-center gap-2 flex-wrap">
                {% if current_path %}
                <a href="{{ url_for('server_files', server_id=server_id, path=parent_path) }}" class="btn-secondary text-sm">
                    <i class="fas fa-arrow-up mr-1"></i> {{ t('go_back') }}
                </a>
                {% endif %}
                <button onclick="showNewFolderModal()" class="btn-secondary text-sm">
                    <i class="fas fa-folder-plus mr-1"></i> {{ t('new_folder') }}
                </button>
                <button onclick="showNewFileModal()" class="btn-secondary text-sm">
                    <i class="fas fa-file-plus mr-1"></i> {{ t('new_file') }}
                </button>
                <button onclick="document.getElementById('fileUpload').click()" class="btn-primary text-sm">
                    <i class="fas fa-upload mr-1"></i> {{ t('upload') }}
                </button>
                <input type="file" id="fileUpload" multiple class="hidden" onchange="uploadFiles(this.files)">
            </div>
        </div>
    </div>
    
    <!-- File List -->
    <div class="card overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full">
                <thead>
                    <tr class="border-b border-white/5 text-left text-sm opacity-60 bg-white/[0.02]">
                        <th class="p-3 w-8"><input type="checkbox" id="selectAll" onclick="toggleSelectAll()"></th>
                        <th class="p-3">{{ t('name') }}</th>
                        <th class="p-3">{{ t('size') }}</th>
                        <th class="p-3">{{ t('modified') }}</th>
                        <th class="p-3 text-right">{{ t('actions') }}</th>
                    </tr>
                </thead>
                <tbody id="fileList">
                    {% for file in files %}
                    <tr class="border-b border-white/5 file-item" data-path="{{ file.path }}" data-dir="{{ '1' if file.is_directory else '0' }}">
                        <td class="p-3"><input type="checkbox" class="file-checkbox" value="{{ file.path }}"></td>
                        <td class="p-3">
                            {% if file.is_directory %}
                            <a href="{{ url_for('server_files', server_id=server_id, path=file.path) }}" class="flex items-center gap-2 hover:text-blue-400 transition-colors">
                                <i class="fas fa-folder text-yellow-400"></i>
                                <span class="font-medium">{{ file.name }}</span>
                            </a>
                            {% else %}
                            <div class="flex items-center gap-2">
                                <i class="fas fa-file text-blue-400"></i>
                                <span>{{ file.name }}</span>
                            </div>
                            {% endif %}
                        </td>
                        <td class="p-3 text-sm opacity-60">{% if file.is_directory %}-{% else %}{{ format_bytes(file.size) }}{% endif %}</td>
                        <td class="p-3 text-sm opacity-60">{{ file.modified|format_datetime }}</td>
                        <td class="p-3 text-right">
                            <div class="flex items-center justify-end gap-1">
                                {% if not file.is_directory %}
                                <button onclick="editFile('{{ file.path }}')" class="p-1.5 rounded-lg hover:bg-white/10 text-blue-400" title="{{ t('edit') }}">
                                    <i class="fas fa-edit text-sm"></i>
                                </button>
                                <a href="/api/server/{{ server_id }}/files/download?path={{ file.path }}" 
                                   class="p-1.5 rounded-lg hover:bg-white/10 text-green-400" title="{{ t('download') }}">
                                    <i class="fas fa-download text-sm"></i>
                                </a>
                                {% endif %}
                                <button onclick="renameFile('{{ file.path }}', '{{ file.name }}')" 
                                        class="p-1.5 rounded-lg hover:bg-white/10 text-yellow-400" title="{{ t('rename') }}">
                                    <i class="fas fa-edit text-sm"></i>
                                </button>
                                <button onclick="deleteFiles(['{{ file.path }}'])" 
                                        class="p-1.5 rounded-lg hover:bg-white/10 text-red-400" title="{{ t('delete') }}">
                                    <i class="fas fa-trash text-sm"></i>
                                </button>
                            </div>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="5" class="p-12 text-center opacity-50">
                            <i class="fas fa-folder-open text-4xl mb-3"></i>
                            <p>{{ t('no_data') }}</p>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    
    <!-- Bulk Actions -->
    <div id="bulkActions" class="card p-4 hidden">
        <div class="flex items-center gap-3">
            <span class="text-sm"><span id="selectedCount">0</span> selected</span>
            <button onclick="downloadSelected()" class="btn-secondary text-sm">
                <i class="fas fa-download mr-1"></i> {{ t('download') }}
            </button>
            <button onclick="zipSelected()" class="btn-secondary text-sm">
                <i class="fas fa-file-archive mr-1"></i> {{ t('zip') }}
            </button>
            <button onclick="deleteSelected()" class="btn-danger text-sm">
                <i class="fas fa-trash mr-1"></i> {{ t('delete') }}
            </button>
        </div>
    </div>
</div>

<!-- Editor Modal -->
<div class="modal" id="editorModal">
    <div class="modal-content" style="max-width: 900px; width: 95%;">
        <div class="flex items-center justify-between mb-4">
            <h3 class="font-semibold" id="editorFilename">file.py</h3>
            <div class="flex gap-2">
                <button onclick="saveFile()" class="btn-primary text-sm">
                    <i class="fas fa-save mr-1"></i> {{ t('save') }}
                </button>
                <button onclick="hideModal('editorModal')" class="btn-secondary text-sm">
                    <i class="fas fa-times"></i>
                </button>
            </div>
        </div>
        <div id="monacoContainer" style="height: 500px; border-radius: 8px; overflow: hidden; border: 1px solid rgba(255,255,255,0.1);"></div>
    </div>
</div>

<!-- New Folder Modal -->
<div class="modal" id="newFolderModal">
    <div class="modal-content" style="max-width: 400px;">
        <h3 class="font-semibold mb-4">{{ t('new_folder') }}</h3>
        <input type="text" id="folderName" class="form-input w-full mb-4" placeholder="folder_name">
        <div class="flex gap-2 justify-end">
            <button onclick="hideModal('newFolderModal')" class="btn-secondary">{{ t('cancel') }}</button>
            <button onclick="createNewFolder()" class="btn-primary">{{ t('create') }}</button>
        </div>
    </div>
</div>

<!-- New File Modal -->
<div class="modal" id="newFileModal">
    <div class="modal-content" style="max-width: 400px;">
        <h3 class="font-semibold mb-4">{{ t('new_file') }}</h3>
        <input type="text" id="newFileName" class="form-input w-full mb-4" placeholder="file.py">
        <div class="flex gap-2 justify-end">
            <button onclick="hideModal('newFileModal')" class="btn-secondary">{{ t('cancel') }}</button>
            <button onclick="createNewFile()" class="btn-primary">{{ t('create') }}</button>
        </div>
    </div>
</div>

<!-- Rename Modal -->
<div class="modal" id="renameModal">
    <div class="modal-content" style="max-width: 400px;">
        <h3 class="font-semibold mb-4">{{ t('rename') }}</h3>
        <input type="hidden" id="renameOldPath">
        <input type="text" id="renameNewName" class="form-input w-full mb-4">
        <div class="flex gap-2 justify-end">
            <button onclick="hideModal('renameModal')" class="btn-secondary">{{ t('cancel') }}</button>
            <button onclick="doRename()" class="btn-primary">{{ t('rename') }}</button>
        </div>
    </div>
</div>

<script>
const serverId = {{ server_id }};
const currentPath = '{{ current_path }}';
let editor = null;
let currentEditPath = null;

function showModal(id) { document.getElementById(id).classList.add('active'); }
function hideModal(id) { document.getElementById(id).classList.remove('active'); }

// File selection
function toggleSelectAll() {
    const checked = document.getElementById('selectAll').checked;
    document.querySelectorAll('.file-checkbox').forEach(cb => cb.checked = checked);
    updateBulkActions();
}

document.querySelectorAll('.file-checkbox').forEach(cb => {
    cb.addEventListener('change', updateBulkActions);
});

function updateBulkActions() {
    const checked = document.querySelectorAll('.file-checkbox:checked');
    const bulk = document.getElementById('bulkActions');
    document.getElementById('selectedCount').textContent = checked.length;
    
    if (checked.length > 0) {
        bulk.classList.remove('hidden');
    } else {
        bulk.classList.add('hidden');
    }
}

function getSelectedPaths() {
    return Array.from(document.querySelectorAll('.file-checkbox:checked')).map(cb => cb.value);
}

async function uploadFiles(files) {
    const formData = new FormData();
    formData.append('path', currentPath);
    for (const file of files) {
        formData.append('files', file);
    }
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/upload`, {
            method: 'POST',
            body: formData
        });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast(`Uploaded ${data.files.length} file(s)`, 'success');
            setTimeout(() => location.reload(), 500);
        }
    } catch (e) {
        showToast('Upload error: ' + e.message, 'error');
    }
}

function showNewFolderModal() { showModal('newFolderModal'); }
function showNewFileModal() { showModal('newFileModal'); }

async function createNewFolder() {
    const name = document.getElementById('folderName').value.trim();
    if (!name) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/new`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: currentPath, name, is_directory: true })
        });
        if (res.ok) {
            showToast('Folder created', 'success');
            hideModal('newFolderModal');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function createNewFile() {
    const name = document.getElementById('newFileName').value.trim();
    if (!name) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/new`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: currentPath, name, is_directory: false })
        });
        if (res.ok) {
            showToast('File created', 'success');
            hideModal('newFileModal');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

function renameFile(path, name) {
    document.getElementById('renameOldPath').value = path;
    document.getElementById('renameNewName').value = name;
    showModal('renameModal');
}

async function doRename() {
    const oldPath = document.getElementById('renameOldPath').value;
    const newName = document.getElementById('renameNewName').value.trim();
    if (!newName) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/rename`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ old_path: oldPath, new_name: newName })
        });
        if (res.ok) {
            showToast('Renamed', 'success');
            hideModal('renameModal');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function deleteFiles(paths) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/delete`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ paths })
        });
        if (res.ok) {
            showToast('Deleted', 'success');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

function deleteSelected() { deleteFiles(getSelectedPaths()); }

async function zipSelected() {
    const paths = getSelectedPaths();
    if (paths.length === 0) return;
    
    try {
        const res = await fetch(`/api/server/${serverId}/files/zip`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ paths, zip_name: 'archive.zip' })
        });
        if (res.ok) {
            showToast('Zipped', 'success');
            location.reload();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function downloadSelected() {
    const paths = getSelectedPaths();
    if (paths.length === 0) return;
    
    if (paths.length === 1) {
        window.location.href = `/api/server/${serverId}/files/download?path=${encodeURIComponent(paths[0])}`;
    } else {
        await zipSelected();
        window.location.href = `/api/server/${serverId}/files/download?path=archive.zip`;
    }
}

// Monaco Editor
async function editFile(path) {
    currentEditPath = path;
    document.getElementById('editorFilename').textContent = path.split('/').pop();
    showModal('editorModal');
    
    // Fetch file content
    try {
        const res = await fetch(`/api/server/${serverId}/files/read?path=${encodeURIComponent(path)}`);
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
            hideModal('editorModal');
            return;
        }
        
        // Initialize Monaco
        if (!editor) {
            require.config({ paths: { 'vs': 'https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.44.0/min/vs' }});
            require(['vs/editor/editor.main'], () => {
                                editor = monaco.editor.create(document.getElementById('monacoContainer'), {
                                    value: data.content,
                                    language: data.language,
                                    theme: 'vs-dark',
                                    fontSize: 14,
                                    fontFamily: 'Consolas, Monaco, monospace',
                                    minimap: { enabled: false },
                                    automaticLayout: true,
                                    scrollBeyondLastLine: false,
                                    renderWhitespace: 'selection',
                                    tabSize: 4,
                                    insertSpaces: true,
                                    wordWrap: 'on',
                                    lineNumbers: 'on',
                                    folding: true,
                                    bracketPairColorization: { enabled: true }
                                });
                            });
        } else {
            editor.setValue(data.content);
            monaco.editor.setModelLanguage(editor.getModel(), data.language);
        }
    } catch (e) {
        showToast('Error loading file: ' + e.message, 'error');
    }
}

async function saveFile() {
    if (!editor || !currentEditPath) return;
    
    const content = editor.getValue();
    try {
        const res = await fetch(`/api/server/${serverId}/files/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: currentEditPath, content })
        });
        if (res.ok) {
            showToast('File saved', 'success');
        }
    } catch (e) {
        showToast('Error saving: ' + e.message, 'error');
    }
}

// Close modals on click outside
window.onclick = function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
}
</script>

<style>
.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}
</style>
{% endblock %}
''',
    'users.html': r'''{% extends "base.html" %}

{% block title %}{{ t('users') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('users') }}{% endblock %}

{% block content %}
<div class="space-y-6">
    <div class="flex items-center justify-between">
        <div></div>
        {% if session.role in ('owner', 'admin') %}
        <a href="{{ url_for('user_create') }}" class="btn-primary">
            <i class="fas fa-plus mr-2"></i>{{ t('create_user') }}
        </a>
        {% endif %}
    </div>
    
    <div class="card overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full">
                <thead>
                    <tr class="border-b border-white/5 text-left text-sm opacity-60 bg-white/[0.02]">
                        <th class="p-4">{{ t('username') }}</th>
                        <th class="p-4">{{ t('email') }}</th>
                        <th class="p-4">{{ t('role') }}</th>
                        <th class="p-4">{{ t('status') }}</th>
                        <th class="p-4">{{ t('max_servers') }}</th>
                        <th class="p-4">{{ t('created_at') }}</th>
                        <th class="p-4">{{ t('actions') }}</th>
                    </tr>
                </thead>
                <tbody>
                    {% for user in users %}
                    <tr class="border-b border-white/5 hover:bg-white/[0.03] transition-colors" id="user-row-{{ user.id }}">
                        <td class="p-4">
                            <div class="flex items-center gap-3">
                                <div class="w-9 h-9 rounded-full flex items-center justify-center text-sm font-bold"
                                     style="background: linear-gradient(135deg, var(--accent), color-mix(in srgb, var(--accent) 70%, white)); color: white;">
                                    {{ user.username[0]|upper }}
                                </div>
                                <span class="font-medium">{{ user.username }}</span>
                                {% if user.id == session.user_id %}
                                <span class="px-2 py-0.5 rounded-full text-xs bg-blue-500/20 text-blue-400">{{ t('you') }}</span>
                                {% endif %}
                            </div>
                        </td>
                        <td class="p-4 text-sm opacity-60">{{ user.email }}</td>
                        <td class="p-4">
                            <span class="px-2 py-1 rounded text-xs font-medium
                                {% if user.role == 'owner' %}bg-purple-500/20 text-purple-400
                                {% elif user.role == 'admin' %}bg-blue-500/20 text-blue-400
                                {% else %}bg-gray-500/20 text-gray-400{% endif %}">
                                {{ t(user.role) }}
                            </span>
                        </td>
                        <td class="p-4">
                            <span class="px-2 py-1 rounded text-xs font-medium
                                {% if user.status == 'active' %}bg-green-500/20 text-green-400
                                {% else %}bg-red-500/20 text-red-400{% endif %}">
                                {{ t(user.status) }}
                            </span>
                        </td>
                        <td class="p-4 text-sm">{{ user.max_servers }}</td>
                        <td class="p-4 text-sm opacity-60">{{ user.created_at|format_datetime }}</td>
                        <td class="p-4">
                            <div class="flex items-center gap-1">
                                <a href="{{ url_for('user_edit', user_id=user.id) }}" 
                                   class="p-2 rounded-lg hover:bg-blue-500/20 transition-colors text-blue-400" title="{{ t('edit') }}">
                                    <i class="fas fa-edit"></i>
                                </a>
                                {% if user.id != session.user_id %}
                                <button onclick="deleteUser({{ user.id }})" 
                                        class="p-2 rounded-lg hover:bg-red-500/20 transition-colors text-red-400" title="{{ t('delete') }}">
                                    <i class="fas fa-trash"></i>
                                </button>
                                {% endif %}
                            </div>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="7" class="p-12 text-center opacity-50">
                            <i class="fas fa-users text-4xl mb-4"></i>
                            <p>{{ t('no_data') }}</p>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>

<script>
async function deleteUser(userId) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    
    try {
        const res = await fetch(`/api/user/${userId}/delete`, { method: 'POST' });
        const data = await res.json();
        if (data.error) {
            showToast(data.error, 'error');
        } else {
            showToast('{{ t("user_deleted") }}', 'success');
            document.getElementById(`user-row-${userId}`)?.remove();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}
</script>
{% endblock %}
''',
    'user_form.html': r'''{% extends "base.html" %}

{% block title %}{% if user %}{{ t('edit_user') }}{% else %}{{ t('create_user') }}{% endif %} - {{ app_name }}{% endblock %}
{% block page_title %}{% if user %}{{ t('edit_user') }}{% else %}{{ t('create_user') }}{% endif %}{% endblock %}

{% block content %}
<div class="max-w-3xl mx-auto">
    <div class="card p-6">
        <form method="POST" action="{% if user %}{{ url_for('user_edit', user_id=user.id) }}{% else %}{{ url_for('user_create') }}{% endif %}">
            <div class="space-y-6">
                <!-- Basic Info -->
                <div>
                    <h3 class="text-lg font-semibold mb-4 pb-2 border-b border-white/10">
                        <i class="fas fa-user mr-2 opacity-60"></i>{{ t('user') }}
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('username') }} *</label>
                            <input type="text" name="username" class="form-input w-full" 
                                   value="{{ user.username if user else '' }}" required
                                   {% if user %}readonly{% endif %} placeholder="johndoe">
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('email') }} *</label>
                            <input type="email" name="email" class="form-input w-full" 
                                   value="{{ user.email if user else '' }}" required
                                   placeholder="user@example.com">
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('password') }} {% if not user %}*{% endif %}</label>
                            <input type="password" name="password" class="form-input w-full" 
                                   {% if not user %}required{% endif %} placeholder="{% if user %}Leave empty to keep current{% else %}••••••••{% endif %}">
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('role') }}</label>
                            <select name="role" class="form-input w-full">
                                <option value="user" {% if user and user.role == 'user' %}selected{% endif %}>{{ t('user') }}</option>
                                {% if session.role == 'owner' %}
                                <option value="admin" {% if user and user.role == 'admin' %}selected{% endif %}>{{ t('admin') }}</option>
                                <option value="owner" {% if user and user.role == 'owner' %}selected{% endif %}>{{ t('owner') }}</option>
                                {% endif %}
                            </select>
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('account_status') }}</label>
                            <select name="status" class="form-input w-full">
                                <option value="active" {% if user and user.status == 'active' %}selected{% endif %}>{{ t('active') }}</option>
                                <option value="suspended" {% if user and user.status == 'suspended' %}selected{% endif %}>{{ t('suspended') }}</option>
                            </select>
                        </div>
                        
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('expires_at') }}</label>
                            <input type="datetime-local" name="expires_at" class="form-input w-full" 
                                   value="{{ user.expires_at if user and user.expires_at else '' }}">
                        </div>
                    </div>
                </div>
                
                <!-- Resource Limits -->
                <div>
                    <h3 class="text-lg font-semibold mb-4 pb-2 border-b border-white/10">
                        <i class="fas fa-sliders-h mr-2 opacity-60"></i>{{ t('resource_limit') }}
                    </h3>
                    
                    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_servers') }}</label>
                            <input type="number" name="max_servers" class="form-input w-full" 
                                   value="{{ user.max_servers if user else '1' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_ram') }} (MB)</label>
                            <input type="number" name="max_ram" class="form-input w-full" 
                                   value="{{ user.max_ram if user else '512' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_cpu') }} (%)</label>
                            <input type="number" name="max_cpu" class="form-input w-full" 
                                   value="{{ user.max_cpu if user else '50' }}" min="0" max="100">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_disk') }} (MB)</label>
                            <input type="number" name="max_disk" class="form-input w-full" 
                                   value="{{ user.max_disk if user else '1024' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_databases') }}</label>
                            <input type="number" name="max_databases" class="form-input w-full" 
                                   value="{{ user.max_databases if user else '1' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_backups') }}</label>
                            <input type="number" name="max_backups" class="form-input w-full" 
                                   value="{{ user.max_backups if user else '2' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('max_ports') }}</label>
                            <input type="number" name="max_ports" class="form-input w-full" 
                                   value="{{ user.max_ports if user else '1' }}" min="0">
                        </div>
                        <div>
                            <label class="block text-sm opacity-60 mb-2">{{ t('user_count') }}</label>
                            <input type="number" name="max_users" class="form-input w-full" 
                                   value="{{ user.max_users if user else '0' }}" min="0">
                        </div>
                    </div>
                </div>
                
                <!-- Actions -->
                <div class="flex items-center justify-end gap-3 pt-4 border-t border-white/10">
                    <a href="{{ url_for('users_list') }}" class="btn-secondary">{{ t('cancel') }}</a>
                    <button type="submit" class="btn-primary">
                        <i class="fas fa-save mr-2"></i>{{ t('save') }}
                    </button>
                </div>
            </div>
        </form>
    </div>
</div>

<style>
.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}
</style>
{% endblock %}
''',
    'settings.html': r'''{% extends "base.html" %}

{% block title %}{{ t('settings') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('settings') }}{% endblock %}

{% block content %}
<div class="max-w-4xl mx-auto">
    <div class="space-y-6">
        <!-- System Settings (Owner Only) -->
        {% if session.role == 'owner' %}
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-6 pb-2 border-b border-white/10">
                <i class="fas fa-cog mr-2 opacity-60"></i>{{ t('system_settings') }}
            </h3>
            
            <form id="systemSettingsForm" class="space-y-4">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('site_name') }}</label>
                        <input type="text" name="site_name" class="form-input w-full" 
                               value="{{ get_setting('site_name', 'NestPanel') }}">
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('site_url') }}</label>
                        <input type="text" name="site_url" class="form-input w-full" 
                               value="{{ get_setting('site_url', '') }}">
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('default_language') }}</label>
                        <select name="default_language" class="form-input w-full">
                            <option value="ar" {% if get_setting('default_language') == 'ar' %}selected{% endif %}>العربية</option>
                            <option value="en" {% if get_setting('default_language') == 'en' %}selected{% endif %}>English</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('default_theme') }}</label>
                        <select name="default_theme" class="form-input w-full">
                            {% for code, tdata in themes.items() %}
                            <option value="{{ code }}" {% if get_setting('default_theme') == code %}selected{% endif %}>{{ tdata.name }}</option>
                            {% endfor %}
                        </select>
                    </div>
                </div>
                
                <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('session_timeout') }} (seconds)</label>
                        <input type="number" name="session_timeout" class="form-input w-full" 
                               value="{{ get_setting('session_timeout', '3600') }}">
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('login_attempts_limit') }}</label>
                        <input type="number" name="login_attempts_limit" class="form-input w-full" 
                               value="{{ get_setting('login_attempts_limit', '5') }}">
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('log_retention_days') }}</label>
                        <input type="number" name="log_retention_days" class="form-input w-full" 
                               value="{{ get_setting('log_retention_days', '30') }}">
                    </div>
                </div>
                
                <div class="flex items-center gap-6 pt-2">
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" name="maintenance_mode" value="1" 
                               {% if get_setting('maintenance_mode') == '1' %}checked{% endif %}>
                        <span class="text-sm">{{ t('maintenance_mode') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" name="api_enabled" value="1" 
                               {% if get_setting('api_enabled') == '1' %}checked{% endif %}>
                        <span class="text-sm">{{ t('api') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" name="registration_enabled" value="1" 
                               {% if get_setting('registration_enabled') == '1' %}checked{% endif %}>
                        <span class="text-sm">{{ t('registration') }}</span>
                    </label>
                </div>
                
                <div>
                    <label class="block text-sm opacity-60 mb-2">{{ t('maintenance_message') }}</label>
                    <textarea name="maintenance_message" class="form-input w-full" rows="2">{{ get_setting('maintenance_message', '') }}</textarea>
                </div>
                
                <div class="flex justify-end pt-2">
                    <button type="button" onclick="saveSystemSettings()" class="btn-primary">
                        <i class="fas fa-save mr-2"></i>{{ t('save_settings') }}
                    </button>
                </div>
            </form>
        </div>
        
        <!-- Telegram Settings (Owner Only) -->
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-6 pb-2 border-b border-white/10">
                <i class="fab fa-telegram mr-2 opacity-60"></i>{{ t('telegram_settings') }}
            </h3>
            
            <div class="space-y-4">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('bot_token') }}</label>
                        <input type="text" id="tgBotToken" class="form-input w-full" 
                               value="{{ telegram.bot_token if telegram else '' }}" placeholder="123456:ABC-DEF...">
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('owner_id') }}</label>
                        <input type="text" id="tgOwnerId" class="form-input w-full" 
                               value="{{ telegram.owner_chat_id if telegram else '' }}" placeholder="123456789">
                    </div>
                </div>
                
                <div class="flex items-center gap-2 mb-4">
                    <input type="checkbox" id="tgEnabled" {% if telegram and telegram.is_enabled %}checked{% endif %}>
                    <label for="tgEnabled" class="text-sm">{{ t('enabled') }}</label>
                </div>
                
                <h4 class="font-medium text-sm opacity-60 mb-2">{{ t('notifications_settings') }}</h4>
                <div class="grid grid-cols-2 md:grid-cols-3 gap-3">
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" id="tgNotifyStart" {% if not telegram or telegram.notify_server_start %}checked{% endif %}>
                        <span class="text-sm">{{ t('server_start') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" id="tgNotifyStop" {% if not telegram or telegram.notify_server_stop %}checked{% endif %}>
                        <span class="text-sm">{{ t('server_stop') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" id="tgNotifyCrash" {% if not telegram or telegram.notify_server_crash %}checked{% endif %}>
                        <span class="text-sm">{{ t('server_crash') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" id="tgNotifyLogin" {% if telegram and telegram.notify_user_login %}checked{% endif %}>
                        <span class="text-sm">{{ t('user_login') }}</span>
                    </label>
                    <label class="flex items-center gap-2 cursor-pointer">
                        <input type="checkbox" id="tgNotifyBackup" {% if not telegram or telegram.notify_backup %}checked{% endif %}>
                        <span class="text-sm">{{ t('backup_complete') }}</span>
                    </label>
                </div>
                
                <div class="flex justify-end gap-2 pt-4">
                    <button type="button" onclick="saveTelegramSettings()" class="btn-primary">
                        <i class="fas fa-save mr-2"></i>{{ t('save') }}
                    </button>
                </div>
            </div>
        </div>
        
        <!-- API Keys (Owner Only) -->
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-6 pb-2 border-b border-white/10">
                <i class="fas fa-key mr-2 opacity-60"></i>{{ t('api_keys') }}
            </h3>
            
            <div class="flex justify-end mb-4">
                <button onclick="showCreateApiKeyModal()" class="btn-primary text-sm">
                    <i class="fas fa-plus mr-1"></i>{{ t('create_api_key') }}
                </button>
            </div>
            
            <div id="apiKeysList" class="space-y-3">
                <p class="text-center opacity-50 py-4">Loading...</p>
            </div>
        </div>
        {% endif %}
        
        <!-- Personal Settings -->
        <div class="card p-6">
            <h3 class="text-lg font-semibold mb-6 pb-2 border-b border-white/10">
                <i class="fas fa-user-cog mr-2 opacity-60"></i>{{ t('appearance') }}
            </h3>
            
            <form method="POST" action="{{ url_for('settings_save') }}" class="space-y-4">
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('language') }}</label>
                        <select name="language" class="form-input w-full">
                            <option value="ar" {% if user and user.language == 'ar' %}selected{% endif %}>العربية</option>
                            <option value="en" {% if user and user.language == 'en' %}selected{% endif %}>English</option>
                        </select>
                    </div>
                    <div>
                        <label class="block text-sm opacity-60 mb-2">{{ t('theme') }}</label>
                        <select name="theme" class="form-input w-full">
                            {% for code, tdata in themes.items() %}
                            <option value="{{ code }}" {% if user and user.theme == code %}selected{% endif %}>{{ tdata.name }}</option>
                            {% endfor %}
                        </select>
                    </div>
                </div>
                
                <div class="flex justify-end">
                    <button type="submit" class="btn-primary">
                        <i class="fas fa-save mr-2"></i>{{ t('save_settings') }}
                    </button>
                </div>
            </form>
        </div>
    </div>
</div>

<!-- Create API Key Modal -->
<div class="modal" id="apiKeyModal">
    <div class="modal-content" style="max-width: 500px;">
        <h3 class="font-semibold mb-4">{{ t('create_api_key') }}</h3>
        <div class="space-y-4">
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('name') }}</label>
                <input type="text" id="apiKeyName" class="form-input w-full" placeholder="My Bot Key">
            </div>
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('permissions') }}</label>
                <select id="apiKeyPermissions" class="form-input w-full">
                    <option value="read">Read Only</option>
                    <option value="servers">Servers Management</option>
                    <option value="users">Users Management</option>
                    <option value="full">Full Access</option>
                </select>
            </div>
            <div>
                <label class="block text-sm opacity-60 mb-1">{{ t('rate_limit') }} (req/min)</label>
                <input type="number" id="apiKeyRateLimit" class="form-input w-full" value="60">
            </div>
            <div class="flex gap-2 justify-end pt-2">
                <button onclick="hideModal('apiKeyModal')" class="btn-secondary">{{ t('cancel') }}</button>
                <button onclick="createApiKey()" class="btn-primary">{{ t('create') }}</button>
            </div>
        </div>
    </div>
</div>

<script>
function showModal(id) { document.getElementById(id).classList.add('active'); }
function hideModal(id) { document.getElementById(id).classList.remove('active'); }

async function saveSystemSettings() {
    const form = document.getElementById('systemSettingsForm');
    const formData = new FormData(form);
    const data = {};
    formData.forEach((v, k) => {
        if (k === 'maintenance_mode' || k === 'api_enabled' || k === 'registration_enabled') {
            data[k] = formData.has(k);
        } else {
            data[k] = v;
        }
    });
    // Add unchecked checkboxes
    ['maintenance_mode', 'api_enabled', 'registration_enabled'].forEach(k => {
        if (!(k in data)) data[k] = false;
    });
    
    try {
        const res = await fetch('/settings/system', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (res.ok) {
            showToast('{{ t("settings_saved") }}', 'success');
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function saveTelegramSettings() {
    const data = {
        bot_token: document.getElementById('tgBotToken').value,
        owner_chat_id: document.getElementById('tgOwnerId').value,
        is_enabled: document.getElementById('tgEnabled').checked,
        notify_server_start: document.getElementById('tgNotifyStart').checked,
        notify_server_stop: document.getElementById('tgNotifyStop').checked,
        notify_server_crash: document.getElementById('tgNotifyCrash').checked,
        notify_user_login: document.getElementById('tgNotifyLogin').checked,
        notify_backup: document.getElementById('tgNotifyBackup').checked
    };
    
    try {
        const res = await fetch('/settings/telegram', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        if (res.ok) {
            showToast('Telegram settings saved', 'success');
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

// API Keys
async function loadApiKeys() {
    try {
        const res = await fetch('/api/keys');
        const keys = await res.json();
        const container = document.getElementById('apiKeysList');
        
        if (keys.length === 0) {
            container.innerHTML = '<p class="text-center opacity-50 py-4">No API keys</p>';
            return;
        }
        
        container.innerHTML = keys.map(k => `
            <div class="p-4 rounded-xl bg-white/5 flex items-center justify-between">
                <div>
                    <p class="font-medium">${k.name}</p>
                    <p class="text-xs opacity-50">${k.permissions} | ${k.rate_limit} req/min | ${k.is_active ? 'Active' : 'Inactive'}</p>
                </div>
                <div class="flex gap-1">
                    <button onclick="regenerateApiKey(${k.id})" class="p-2 rounded-lg hover:bg-white/10 text-blue-400" title="Regenerate">
                        <i class="fas fa-sync"></i>
                    </button>
                    <button onclick="${k.is_active ? `revokeApiKey(${k.id})` : `activateApiKey(${k.id})`}" class="p-2 rounded-lg hover:bg-white/10 ${k.is_active ? 'text-red-400' : 'text-green-400'}" title="${k.is_active ? 'Revoke' : 'Activate'}">
                        <i class="fas fa-${k.is_active ? 'times' : 'check'}"></i>
                    </button>
                    <button onclick="deleteApiKey(${k.id})" class="p-2 rounded-lg hover:bg-white/10 text-red-400" title="Delete">
                        <i class="fas fa-trash"></i>
                    </button>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error('Error loading API keys:', e);
    }
}

function showCreateApiKeyModal() { showModal('apiKeyModal'); }

async function createApiKey() {
    const data = {
        name: document.getElementById('apiKeyName').value,
        permissions: document.getElementById('apiKeyPermissions').value,
        rate_limit: parseInt(document.getElementById('apiKeyRateLimit').value)
    };
    
    try {
        const res = await fetch('/api/keys', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        const result = await res.json();
        if (result.api_key) {
            showToast('API Key: ' + result.api_key, 'success');
            hideModal('apiKeyModal');
            loadApiKeys();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function regenerateApiKey(id) {
    try {
        const res = await fetch(`/api/keys/${id}/regenerate`, { method: 'POST' });
        const data = await res.json();
        if (data.api_key) {
            showToast('New Key: ' + data.api_key, 'success');
            loadApiKeys();
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}

async function revokeApiKey(id) {
    try {
        await fetch(`/api/keys/${id}/revoke`, { method: 'POST' });
        loadApiKeys();
    } catch (e) {}
}

async function activateApiKey(id) {
    try {
        await fetch(`/api/keys/${id}/activate`, { method: 'POST' });
        loadApiKeys();
    } catch (e) {}
}

async function deleteApiKey(id) {
    if (!confirm('{{ t("confirm_delete") }}')) return;
    try {
        await fetch(`/api/keys/${id}/delete`, { method: 'POST' });
        loadApiKeys();
    } catch (e) {}
}

{% if session.role == 'owner' %}
loadApiKeys();
{% endif %}

window.onclick = function(e) {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
}
</script>

<style>
.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}
</style>
{% endblock %}
''',
    'logs.html': r'''{% extends "base.html" %}

{% block title %}{{ t('logs') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('logs') }}{% endblock %}

{% block content %}
<div class="space-y-6">
    <div class="flex items-center justify-between">
        <div class="flex items-center gap-3">
            <input type="text" id="logSearch" class="form-input" placeholder="{{ t('search') }}..." 
                   style="min-width: 250px;" onkeyup="searchLogs()">
        </div>
        {% if session.role == 'owner' %}
        <button onclick="clearAllLogs()" class="btn-danger text-sm">
            <i class="fas fa-trash mr-1"></i>{{ t('clear') }}
        </button>
        {% endif %}
    </div>
    
    <div class="card overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full" id="logsTable">
                <thead>
                    <tr class="border-b border-white/5 text-left text-sm opacity-60 bg-white/[0.02]">
                        <th class="p-4">{{ t('created_at') }}</th>
                        <th class="p-4">{{ t('username') }}</th>
                        <th class="p-4">{{ t('action') }}</th>
                        <th class="p-4">{{ t('details') }}</th>
                        <th class="p-4">IP</th>
                    </tr>
                </thead>
                <tbody>
                    {% for log in logs %}
                    <tr class="border-b border-white/5 hover:bg-white/[0.03] transition-colors log-row">
                        <td class="p-4 text-sm opacity-60 whitespace-nowrap">{{ log.created_at|format_datetime }}</td>
                        <td class="p-4 text-sm font-medium">{{ log.username or 'System' }}</td>
                        <td class="p-4">
                            <span class="px-2 py-1 rounded text-xs
                                {% if 'login' in log.action %}bg-blue-500/20 text-blue-400
                                {% elif 'create' in log.action %}bg-green-500/20 text-green-400
                                {% elif 'delete' in log.action %}bg-red-500/20 text-red-400
                                {% elif 'edit' in log.action %}bg-yellow-500/20 text-yellow-400
                                {% elif 'start' in log.action %}bg-green-500/20 text-green-400
                                {% elif 'stop' in log.action %}bg-red-500/20 text-red-400
                                {% else %}bg-gray-500/20 text-gray-400{% endif %}">
                                {{ log.action }}
                            </span>
                        </td>
                        <td class="p-4 text-sm opacity-80">{{ log.details or '-' }}</td>
                        <td class="p-4 text-sm opacity-50 font-mono">{{ log.ip_address or '-' }}</td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="5" class="p-12 text-center opacity-50">
                            <i class="fas fa-clipboard text-4xl mb-4"></i>
                            <p>{{ t('no_data') }}</p>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
</div>

<script>
function searchLogs() {
    const term = document.getElementById('logSearch').value.toLowerCase();
    document.querySelectorAll('.log-row').forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(term) ? '' : 'none';
    });
}

async function clearAllLogs() {
    if (!confirm('{{ t("confirm_delete") }} All logs?')) return;
    try {
        const res = await fetch('/api/logs/clear', { method: 'POST' });
        if (res.ok) {
            showToast('Logs cleared', 'success');
            setTimeout(() => location.reload(), 500);
        }
    } catch (e) {
        showToast('Error: ' + e.message, 'error');
    }
}
</script>

<style>
.form-input {
    background: rgba(15, 23, 42, 0.6);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    padding: 10px 14px;
    color: inherit;
    outline: none;
    transition: all 0.2s;
}

.form-input:focus {
    border-color: var(--accent);
}
</style>
{% endblock %}
''',
    'api_docs.html': r'''{% extends "base.html" %}

{% block title %}{{ t('api_documentation') }} - {{ app_name }}{% endblock %}
{% block page_title %}{{ t('api_documentation') }}{% endblock %}

{% block content %}
<div class="max-w-5xl mx-auto">
    <div class="card p-6 mb-6">
        <div class="flex items-center gap-4 mb-6">
            <div class="w-14 h-14 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
                <i class="fas fa-code text-2xl text-white"></i>
            </div>
            <div>
                <h2 class="text-2xl font-bold">{{ app_name }} API</h2>
                <p class="opacity-60">REST API for server management and automation</p>
            </div>
        </div>
        
        <div class="p-4 rounded-xl bg-white/5 border border-white/10 mb-6">
            <p class="text-sm opacity-60 mb-2">Base URL</p>
            <code class="text-lg font-mono text-blue-400">{{ base_url }}</code>
        </div>
        
        <div class="space-y-2">
            <h3 class="font-semibold mb-3">Authentication</h3>
            <p class="text-sm opacity-60">API requests require authentication using an API Key in the header:</p>
            <pre class="p-3 rounded-lg bg-black/50 text-sm font-mono overflow-x-auto">Authorization: Bearer YOUR_API_KEY</pre>
        </div>
    </div>
    
    <!-- Endpoints -->
    <div class="space-y-4">
        {% set methods = {'GET': 'bg-green-500/20 text-green-400', 'POST': 'bg-blue-500/20 text-blue-400', 
                          'PUT': 'bg-yellow-500/20 text-yellow-400', 'DELETE': 'bg-red-500/20 text-red-400'} %}
        
        {% for ep in endpoints %}
        <div class="card p-5">
            <div class="flex items-center gap-3 mb-3">
                <span class="px-3 py-1 rounded-lg text-xs font-bold {{ methods[ep.method] }}">
                    {{ ep.method }}
                </span>
                <code class="font-mono text-sm">{{ ep.path }}</code>
            </div>
            <p class="text-sm opacity-60">{{ ep.desc }}</p>
            
            {% if ep.method == 'POST' and 'server' in ep.path %}
            <div class="mt-3 p-3 rounded-lg bg-black/30">
                <p class="text-xs opacity-40 mb-2">{{ t('example') }} Request:</p>
                <pre class="text-xs font-mono overflow-x-auto">
curl -X POST "{{ base_url }}{{ ep.path }}" \\\\
  -H "Authorization: Bearer YOUR_API_KEY" \\\\
  -H "Content-Type: application/json" \\\\
  -d '{"name": "My Server", "runtime": "python", "port": 8000}'</pre>
            </div>
            {% elif ep.method == 'GET' %}
            <div class="mt-3 p-3 rounded-lg bg-black/30">
                <p class="text-xs opacity-40 mb-2">{{ t('example') }} Request:</p>
                <pre class="text-xs font-mono overflow-x-auto">
curl -X GET "{{ base_url }}{{ ep.path }}" \\\\
  -H "Authorization: Bearer YOUR_API_KEY"</pre>
            </div>
            {% endif %}
        </div>
        {% endfor %}
    </div>
    
    <!-- Response Codes -->
    <div class="card p-6 mt-6">
        <h3 class="font-semibold mb-4">{{ t('response') }} Codes</h3>
        <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-green-500/20 text-green-400">200</span>
                <span class="text-sm">OK - Request successful</span>
            </div>
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-blue-500/20 text-blue-400">201</span>
                <span class="text-sm">Created - Resource created</span>
            </div>
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-red-500/20 text-red-400">400</span>
                <span class="text-sm">Bad Request - Invalid parameters</span>
            </div>
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-red-500/20 text-red-400">401</span>
                <span class="text-sm">Unauthorized - Authentication required</span>
            </div>
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-red-500/20 text-red-400">403</span>
                <span class="text-sm">Forbidden - Insufficient permissions</span>
            </div>
            <div class="flex items-center gap-3 p-3 rounded-lg bg-white/5">
                <span class="px-2 py-1 rounded text-xs font-bold bg-red-500/20 text-red-400">404</span>
                <span class="text-sm">Not Found - Resource doesn't exist</span>
            </div>
        </div>
    </div>
    
    <!-- WebSocket -->
    <div class="card p-6 mt-6">
        <h3 class="font-semibold mb-4"><i class="fas fa-bolt mr-2 text-yellow-400"></i>WebSocket / Socket.IO</h3>
        <p class="text-sm opacity-60 mb-4">Real-time console and status updates via Socket.IO:</p>
        
        <div class="space-y-3">
            <div class="p-3 rounded-lg bg-black/30">
                <p class="text-xs font-bold text-blue-400 mb-1">Connection</p>
                <pre class="text-xs font-mono">const socket = io('{{ base_url }}');</pre>
            </div>
            <div class="p-3 rounded-lg bg-black/30">
                <p class="text-xs font-bold text-green-400 mb-1">Join Server Room</p>
                <pre class="text-xs font-mono">socket.emit('join_server', { server_id: 1 });</pre>
            </div>
            <div class="p-3 rounded-lg bg-black/30">
                <p class="text-xs font-bold text-purple-400 mb-1">Listen for Console Output</p>
                <pre class="text-xs font-mono">socket.on('console_output', (data) => {
  console.log(data.line);
});</pre>
            </div>
            <div class="p-3 rounded-lg bg-black/30">
                <p class="text-xs font-bold text-yellow-400 mb-1">Send Command</p>
                <pre class="text-xs font-mono">socket.emit('console_command', { 
  server_id: 1, 
  command: 'help' 
});</pre>
            </div>
        </div>
    </div>
</div>
{% endblock %}
''',
    'status_page.html': r'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Status - {{ app_name }}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    <style>
        body {
            background: #0f172a;
            color: #e2e8f0;
            font-family: 'Segoe UI', system-ui, sans-serif;
        }
        .status-dot {
            width: 10px;
            height: 10px;
            border-radius: 50%;
            display: inline-block;
        }
        .status-running { background: #22c55e; box-shadow: 0 0 8px #22c55e66; }
        .status-stopped { background: #6b7280; }
        .status-starting { background: #3b82f6; animation: pulse 1.5s infinite; }
        .status-stopping { background: #f59e0b; animation: pulse 1.5s infinite; }
        .status-crashed { background: #ef4444; box-shadow: 0 0 8px #ef444466; }
        @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
    </style>
</head>
<body class="min-h-screen">
    <div class="max-w-6xl mx-auto px-4 py-8">
        <!-- Header -->
        <div class="text-center mb-10">
            <div class="inline-flex items-center gap-3 mb-4">
                <div class="w-14 h-14 rounded-2xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg">
                    <i class="fas fa-server text-2xl text-white"></i>
                </div>
                <h1 class="text-4xl font-bold">{{ app_name }} Status</h1>
            </div>
            <p class="opacity-60">Real-time system status and server health</p>
            <p class="text-sm opacity-40 mt-1" id="lastUpdate">Last updated: just now</p>
        </div>
        
        <!-- Overall Status -->
        <div class="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
            <div class="bg-slate-800/50 border border-white/10 rounded-xl p-6 text-center">
                <p class="text-sm opacity-60 mb-1">Total Servers</p>
                <p class="text-3xl font-bold" id="statTotal">{{ total }}</p>
            </div>
            <div class="bg-green-500/10 border border-green-500/20 rounded-xl p-6 text-center">
                <p class="text-sm text-green-400 mb-1">Online</p>
                <p class="text-3xl font-bold text-green-400" id="statOnline">{{ online }}</p>
            </div>
            <div class="bg-gray-500/10 border border-gray-500/20 rounded-xl p-6 text-center">
                <p class="text-sm text-gray-400 mb-1">Offline</p>
                <p class="text-3xl font-bold text-gray-400" id="statOffline">{{ offline }}</p>
            </div>
            <div class="bg-red-500/10 border border-red-500/20 rounded-xl p-6 text-center">
                <p class="text-sm text-red-400 mb-1">Issues</p>
                <p class="text-3xl font-bold text-red-400" id="statIssues">{{ issues }}</p>
            </div>
        </div>
        
        <!-- System Resources -->
        <div class="bg-slate-800/50 border border-white/10 rounded-xl p-6 mb-8">
            <h2 class="text-lg font-semibold mb-4"><i class="fas fa-chart-line mr-2 opacity-60"></i>System Resources</h2>
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div>
                    <div class="flex justify-between text-sm mb-2">
                        <span>CPU</span>
                        <span id="cpuVal">{{ "%.1f"|format(sys_stats.cpu) }}%</span>
                    </div>
                    <div class="h-3 bg-white/10 rounded-full overflow-hidden">
                        <div id="cpuBar" class="h-full bg-gradient-to-r from-green-500 to-green-400 rounded-full transition-all" style="width: {{ sys_stats.cpu }}%"></div>
                    </div>
                </div>
                <div>
                    <div class="flex justify-between text-sm mb-2">
                        <span>RAM</span>
                        <span id="ramVal">{{ "%.0f"|format(sys_stats.ram_percent) }}%</span>
                    </div>
                    <div class="h-3 bg-white/10 rounded-full overflow-hidden">
                        <div id="ramBar" class="h-full bg-gradient-to-r from-orange-500 to-orange-400 rounded-full transition-all" style="width: {{ sys_stats.ram_percent }}%"></div>
                    </div>
                </div>
                <div>
                    <div class="flex justify-between text-sm mb-2">
                        <span>Disk</span>
                        <span id="diskVal">{{ sys_stats.disk_percent }}%</span>
                    </div>
                    <div class="h-3 bg-white/10 rounded-full overflow-hidden">
                        <div id="diskBar" class="h-full bg-gradient-to-r from-red-500 to-red-400 rounded-full transition-all" style="width: {{ sys_stats.disk_percent }}%"></div>
                    </div>
                </div>
            </div>
        </div>
        
        <!-- Servers List -->
        <div class="bg-slate-800/50 border border-white/10 rounded-xl overflow-hidden">
            <div class="p-6 border-b border-white/10">
                <h2 class="text-lg font-semibold"><i class="fas fa-server mr-2 opacity-60"></i>Servers</h2>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full">
                    <thead>
                        <tr class="border-b border-white/5 text-left text-sm opacity-60 bg-white/[0.02]">
                            <th class="p-4">Server</th>
                            <th class="p-4">Status</th>
                            <th class="p-4">Runtime</th>
                            <th class="p-4">Port</th>
                            <th class="p-4">Uptime</th>
                            <th class="p-4">Response</th>
                        </tr>
                    </thead>
                    <tbody id="serversTable">
                        {% for server in servers %}
                        <tr class="border-b border-white/5" data-server-id="{{ server.id }}">
                            <td class="p-4 font-medium">{{ server.name }}</td>
                            <td class="p-4">
                                <span class="status-dot status-{{ server.status }}"></span>
                                <span class="text-sm ml-1">{{ server.status }}</span>
                            </td>
                            <td class="p-4 text-sm">{{ server.runtime }}</td>
                            <td class="p-4 text-sm font-mono">{{ server.port }}</td>
                            <td class="p-4 text-sm opacity-60" id="uptime-{{ server.id }}">
                                {% if server.started_at and server.status == 'running' %}
                                    {{ ((now - server.started_at).total_seconds())|format_uptime if now else '-' }}
                                {% else %}-{% endif %}
                            </td>
                            <td class="p-4 text-sm" id="ping-{{ server.id }}">~1ms</td>
                        </tr>
                        {% else %}
                        <tr><td colspan="6" class="p-8 text-center opacity-50">No servers</td></tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
        
        <div class="text-center mt-8 opacity-40 text-sm">
            <p>Auto-refreshing every 10 seconds</p>
            <p class="mt-1">Powered by {{ app_name }} v{{ app_version }}</p>
        </div>
    </div>
    
    <script>
        async function refreshStatus() {
            try {
                const res = await fetch('/api/status');
                const data = await res.json();
                
                document.getElementById('lastUpdate').textContent = 'Last updated: ' + new Date().toLocaleTimeString();
                
                if (data.system) {
                    document.getElementById('cpuVal').textContent = data.system.cpu.toFixed(1) + '%';
                    document.getElementById('cpuBar').style.width = data.system.cpu + '%';
                    document.getElementById('ramVal').textContent = data.system.ram_percent.toFixed(0) + '%';
                    document.getElementById('ramBar').style.width = data.system.ram_percent + '%';
                }
                
                if (data.servers) {
                    let online = 0, offline = 0, issues = 0;
                    data.servers.forEach(s => {
                        if (s.status === 'running') online++;
                        else if (s.status === 'stopped') offline++;
                        else issues++;
                    });
                    document.getElementById('statTotal').textContent = data.servers.length;
                    document.getElementById('statOnline').textContent = online;
                    document.getElementById('statOffline').textContent = offline;
                    document.getElementById('statIssues').textContent = issues;
                }
            } catch (e) {}
        }
        
        setInterval(refreshStatus, 10000);
    </script>
</body>
</html>
''',
}

# Override Flask template loader to use embedded templates
_template_loader = DictLoader(TEMPLATES)
app.jinja_env.loader = _template_loader
app.jinja_loader = _template_loader

socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

# Ensure directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(SERVERS_DIR, exist_ok=True)
os.makedirs(BACKUPS_DIR, exist_ok=True)

# endregion

# region ==================== DATABASE ====================
class Database:
    def __init__(self, db_path):
        self.db_path = db_path
    
    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn
    
    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                role TEXT DEFAULT 'user' CHECK(role IN ('owner', 'admin', 'user')),
                status TEXT DEFAULT 'active' CHECK(status IN ('active', 'suspended')),
                max_servers INTEGER DEFAULT 1,
                max_ram INTEGER DEFAULT 512,
                max_cpu INTEGER DEFAULT 50,
                max_disk INTEGER DEFAULT 1024,
                max_databases INTEGER DEFAULT 1,
                max_backups INTEGER DEFAULT 2,
                max_ports INTEGER DEFAULT 1,
                max_users INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                expires_at TIMESTAMP,
                last_login TIMESTAMP,
                login_attempts INTEGER DEFAULT 0,
                locked_until TIMESTAMP,
                theme TEXT DEFAULT 'dark',
                language TEXT DEFAULT 'ar',
                api_enabled INTEGER DEFAULT 0,
                telegram_id TEXT,
                notification_settings TEXT DEFAULT '{}'
            )
        ''')
        
        # Servers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS servers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                owner_id INTEGER NOT NULL,
                runtime TEXT NOT NULL CHECK(runtime IN ('python', 'php', 'nodejs')),
                status TEXT DEFAULT 'stopped' CHECK(status IN ('running', 'stopped', 'starting', 'stopping', 'crashed')),
                ram INTEGER DEFAULT 512,
                cpu INTEGER DEFAULT 50,
                disk INTEGER DEFAULT 1024,
                port INTEGER NOT NULL,
                startup_cmd TEXT,
                env_vars TEXT DEFAULT '{}',
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                stopped_at TIMESTAMP,
                pid INTEGER,
                auto_start INTEGER DEFAULT 0,
                crash_count INTEGER DEFAULT 0,
                last_crash TIMESTAMP,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Server users (sub-users)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS server_users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                permissions TEXT DEFAULT 'view,console',
                added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                added_by INTEGER,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                UNIQUE(server_id, user_id)
            )
        ''')
        
        # Files table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                path TEXT NOT NULL,
                name TEXT NOT NULL,
                size INTEGER DEFAULT 0,
                is_directory INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        ''')
        
        # Databases table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS databases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                db_type TEXT DEFAULT 'sqlite',
                size INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_backup TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        ''')
        
        # Schedules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                cron_expression TEXT NOT NULL,
                action TEXT NOT NULL,
                payload TEXT,
                is_enabled INTEGER DEFAULT 1,
                last_run TIMESTAMP,
                next_run TIMESTAMP,
                run_count INTEGER DEFAULT 0,
                fail_count INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        ''')
        
        # Backups table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                path TEXT NOT NULL,
                size INTEGER DEFAULT 0,
                is_auto INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        ''')
        
        # Activity logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                server_id INTEGER,
                action TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                user_agent TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # System logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT DEFAULT 'info',
                category TEXT DEFAULT 'system',
                message TEXT NOT NULL,
                details TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Settings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # API Keys
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS api_keys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                key_hash TEXT UNIQUE NOT NULL,
                owner_id INTEGER NOT NULL,
                permissions TEXT DEFAULT 'read',
                rate_limit INTEGER DEFAULT 60,
                requests_count INTEGER DEFAULT 0,
                allowed_ips TEXT,
                expires_at TIMESTAMP,
                last_used TIMESTAMP,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Telegram settings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS telegram_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_token TEXT,
                owner_chat_id TEXT,
                is_enabled INTEGER DEFAULT 0,
                notify_server_start INTEGER DEFAULT 1,
                notify_server_stop INTEGER DEFAULT 1,
                notify_server_crash INTEGER DEFAULT 1,
                notify_user_login INTEGER DEFAULT 0,
                notify_backup INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Notifications
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                message TEXT,
                type TEXT DEFAULT 'info',
                is_read INTEGER DEFAULT 0,
                link TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Sessions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                session_token TEXT UNIQUE NOT NULL,
                ip_address TEXT,
                user_agent TEXT,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # IP Blacklist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ip_blacklist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_address TEXT NOT NULL,
                reason TEXT,
                blocked_by INTEGER,
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # IP Whitelist
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ip_whitelist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ip_address TEXT NOT NULL,
                description TEXT,
                added_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert default settings
        defaults = [
            ('site_name', 'NestPanel'),
            ('site_logo', '/static/img/logo.png'),
            ('site_url', 'http://localhost:5000'),
            ('theme', 'dark'),
            ('language', 'ar'),
            ('maintenance_mode', '0'),
            ('maintenance_message', 'المنصة في وضع الصيانة. سنعود قريباً.'),
            ('registration_enabled', '1'),
            ('default_theme', 'dark'),
            ('default_language', 'ar'),
            ('api_enabled', '1'),
            ('telegram_enabled', '0'),
            ('version', '1.0.0'),
            ('max_upload_size', '524288000'),
            ('session_timeout', '3600'),
            ('login_attempts_limit', '5'),
            ('lockout_duration', '900'),
            ('rate_limit_requests', '100'),
            ('rate_limit_window', '60'),
            ('auto_backup_enabled', '1'),
            ('auto_backup_interval', '86400'),
            ('console_history_limit', '1000'),
            ('log_retention_days', '30'),
        ]
        
        for key, value in defaults:
            cursor.execute('INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)', (key, value))
        
        # Create default owner account
        cursor.execute('SELECT id FROM users WHERE role = ?', ('owner',))
        if not cursor.fetchone():
            hashed_pw = generate_password_hash('admin')
            cursor.execute('''
                INSERT OR IGNORE INTO users 
                (username, password, email, role, status, max_servers, max_ram, max_cpu, max_disk, 
                 max_databases, max_backups, max_ports, max_users, theme, language)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', ('admin', hashed_pw, 'admin@nestpanel.local', 'owner', 'active', 
                  9999, 999999, 999, 999999, 999, 999, 999, 999, 'dark', 'ar'))
        
        conn.commit()
        conn.close()
        
        logging.info("Database initialized successfully")

db = Database(DB_PATH)

# endregion

# region ==================== HELPERS ====================
def get_setting(key, default=None):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = ?', (key,))
        row = cursor.fetchone()
        conn.close()
        return row['value'] if row else default
    except:
        return default

def set_setting(key, value):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO settings (key, value, updated_at) 
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
        ''', (key, value))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logging.error(f"Error setting {key}: {e}")
        return False

def t(key, *args):
    """Translate key to current language"""
    lang = session.get('language', get_setting('default_language', 'ar'))
    translations = TRANSLATIONS.get(lang, TRANSLATIONS['en'])
    text = translations.get(key, TRANSLATIONS['en'].get(key, key))
    if args:
        try:
            text = text.format(*args)
        except:
            pass
    return text

def get_current_theme():
    if 'user_id' in session:
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT theme FROM users WHERE id = ?', (session['user_id'],))
            row = cursor.fetchone()
            conn.close()
            if row:
                return row['theme']
        except:
            pass
    return session.get('theme', get_setting('theme', 'dark'))

def get_theme_data():
    theme = get_current_theme()
    return THEMES.get(theme, THEMES['dark'])

def generate_id(length=8):
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def generate_api_key():
    return 'np_' + secrets.token_urlsafe(32)

def format_bytes(size):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} PB"

def format_uptime(seconds):
    if not seconds:
        return "0s"
    days = int(seconds // 86400)
    hours = int((seconds % 86400) // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{days}m")
    if secs > 0 or not parts:
        parts.append(f"{secs}s")
    return " ".join(parts)

def log_activity(user_id, action, details=None, server_id=None):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO activity_logs (user_id, server_id, action, details, ip_address, user_agent)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, server_id, action, details, request.remote_addr if request else None,
              request.user_agent.string if request and request.user_agent else None))
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"Error logging activity: {e}")

def add_notification(user_id, title, message, type='info', link=None):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO notifications (user_id, title, message, type, link)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, title, message, type, link))
        conn.commit()
        conn.close()
    except Exception as e:
        logging.error(f"Error adding notification: {e}")

def get_unread_notifications_count(user_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) as count FROM notifications WHERE user_id = ? AND is_read = 0', (user_id,))
        row = cursor.fetchone()
        conn.close()
        return row['count'] if row else 0
    except:
        return 0

def require_auth(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Unauthorized'}), 401
            flash(t('session_expired'), 'warning')
            return redirect(url_for('login'))
        
        # Check session expiry
        if session.get('expires_at'):
            if datetime.now() > datetime.fromisoformat(session['expires_at']):
                session.clear()
                if request.is_json:
                    return jsonify({'error': 'Session expired'}), 401
                flash(t('session_expired'), 'warning')
                return redirect(url_for('login'))
        
        # Update last active
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = ?', (session['user_id'],))
            conn.commit()
            conn.close()
        except:
            pass
        
        return f(*args, **kwargs)
    return decorated

def require_role(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                if request.is_json:
                    return jsonify({'error': 'Access denied'}), 403
                flash(t('access_denied'), 'error')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated
    return decorator

def server_access_required(f):
    @wraps(f)
    def decorated(server_id, *args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        
        user_id = session['user_id']
        role = session.get('role', 'user')
        
        if role == 'owner':
            return f(server_id, *args, **kwargs)
        
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT owner_id FROM servers WHERE id = ?', (server_id,))
            server = cursor.fetchone()
            conn.close()
            
            if not server:
                abort(404)
            
            if server['owner_id'] == user_id or role == 'admin':
                return f(server_id, *args, **kwargs)
            
            # Check if sub-user
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT permissions FROM server_users WHERE server_id = ? AND user_id = ?',
                          (server_id, user_id))
            su = cursor.fetchone()
            conn.close()
            
            if su:
                return f(server_id, *args, **kwargs)
            
            abort(403)
        except Exception as e:
            logging.error(f"Server access check error: {e}")
            abort(500)
    return decorated

def get_system_stats():
    try:
        import psutil
        cpu_percent = psutil.cpu_percent(interval=0.5)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            'cpu': round(cpu_percent, 1),
            'ram_used': memory.used,
            'ram_total': memory.total,
            'ram_percent': memory.percent,
            'disk_used': disk.used,
            'disk_total': disk.total,
            'disk_percent': round(disk.percent, 1),
        }
    except ImportError:
        return {
            'cpu': random.uniform(5, 25),
            'ram_used': 2 * 1024**3,
            'ram_total': 8 * 1024**3,
            'ram_percent': 25,
            'disk_used': 50 * 1024**3,
            'disk_total': 500 * 1024**3,
            'disk_percent': 10,
        }

def get_db_stats():
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM servers')
        total_servers = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM servers WHERE status = ?', ('running',))
        running_servers = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM users WHERE role = ?', ('user',))
        total_users = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM users')
        all_users = cursor.fetchone()['count']
        
        cursor.execute('SELECT COUNT(*) as count FROM backups')
        total_backups = cursor.fetchone()['count']
        
        conn.close()
        
        return {
            'total_servers': total_servers,
            'running_servers': running_servers,
            'total_users': total_users,
            'all_users': all_users,
            'total_backups': total_backups
        }
    except Exception as e:
        logging.error(f"Error getting DB stats: {e}")
        return {'total_servers': 0, 'running_servers': 0, 'total_users': 0, 'all_users': 0, 'total_backups': 0}

# Process manager for servers
server_processes = {}

def get_server_dir(server_id):
    return os.path.join(SERVERS_DIR, str(server_id))

def ensure_server_dir(server_id):
    sdir = get_server_dir(server_id)
    os.makedirs(sdir, exist_ok=True)
    return sdir

# endregion


# region ==================== CONTEXT PROCESSORS & TEMPLATE FILTERS ====================
@app.context_processor
def inject_globals():
    theme_data = get_theme_data()
    current_lang = session.get('language', get_setting('default_language', 'ar'))
    unread_count = 0
    if 'user_id' in session:
        unread_count = get_unread_notifications_count(session['user_id'])
    
    return {
        't': t,
        'theme': theme_data,
        'current_lang': current_lang,
        'available_themes': THEMES,
        'available_languages': {'ar': 'العربية', 'en': 'English'},
        'app_name': get_setting('site_name', 'NestPanel'),
        'app_version': get_setting('version', '1.0.0'),
        'unread_notifications': unread_count,
        'get_setting': get_setting,
    }

@app.template_filter('format_bytes')
def format_bytes_filter(size):
    return format_bytes(size)

@app.template_filter('format_datetime')
def format_datetime_filter(value):
    if not value:
        return '-'
    try:
        dt = datetime.fromisoformat(str(value)) if isinstance(value, str) else value
        return dt.strftime('%Y-%m-%d %H:%M')
    except:
        return str(value)

@app.template_filter('time_ago')
def time_ago_filter(value):
    if not value:
        return '-'
    try:
        dt = datetime.fromisoformat(str(value)) if isinstance(value, str) else value
        now = datetime.now()
        diff = now - dt
        seconds = diff.total_seconds()
        
        if seconds < 60:
            return t('just_now')
        elif seconds < 3600:
            return f"{int(seconds // 60)} {t('minutes_ago')}"
        elif seconds < 86400:
            return f"{int(seconds // 3600)} {t('hours_ago')}"
        elif seconds < 604800:
            return f"{int(seconds // 86400)} {t('days_ago')}"
        else:
            return dt.strftime('%Y-%m-%d')
    except:
        return str(value)

# endregion

# region ==================== AUTH ROUTES ====================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    
    # Generate captcha
    if request.method == 'GET' or 'captcha_answer' not in session:
        a = random.randint(1, 15)
        b = random.randint(1, 15)
        op = random.choice(['+', '-'])
        if op == '+':
            answer = a + b
            question = f"{a} + {b}"
        else:
            if a < b:
                a, b = b, a
            answer = a - b
            question = f"{a} - {b}"
        session['captcha_answer'] = str(answer)
        session['captcha_question'] = question
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        captcha = request.form.get('captcha', '').strip()
        
        if captcha != session.get('captcha_answer'):
            flash(t('invalid_captcha'), 'error')
            # Regenerate captcha
            a = random.randint(1, 15)
            b = random.randint(1, 15)
            op = random.choice(['+', '-'])
            if op == '+':
                answer = a + b
                question = f"{a} + {b}"
            else:
                if a < b:
                    a, b = b, a
                answer = a - b
                question = f"{a} - {b}"
            session['captcha_answer'] = str(answer)
            session['captcha_question'] = question
            return render_template('login.html', captcha_question=question)
        
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE username = ? AND status = ?', (username, 'active'))
            user = cursor.fetchone()
            conn.close()
            
            if user and check_password_hash(user['password'], password):
                # Clear login attempts
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('UPDATE users SET login_attempts = 0, locked_until = NULL, last_login = CURRENT_TIMESTAMP WHERE id = ?',
                              (user['id'],))
                conn.commit()
                conn.close()
                
                # Set session
                session.permanent = True
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                session['language'] = user['language']
                session['theme'] = user['theme']
                session['expires_at'] = (datetime.now() + timedelta(hours=24)).isoformat()
                
                log_activity(user['id'], 'login', f"User {username} logged in")
                add_notification(user['id'], t('login_success'), f"{t('welcome')}, {username}!", 'success')
                
                flash(t('login_success'), 'success')
                return redirect(url_for('dashboard'))
            else:
                flash(t('invalid_credentials'), 'error')
        except Exception as e:
            logging.error(f"Login error: {e}")
            flash(t('error_occurred'), 'error')
    
    return render_template('login.html', captcha_question=session.get('captcha_question', '1 + 1'))

@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_activity(session['user_id'], 'logout', f"User {session.get('username')} logged out")
    session.clear()
    flash(t('logout_success'), 'success')
    return redirect(url_for('login'))

# endregion

# region ==================== MAIN ROUTES ====================
@app.route('/')
@require_auth
def index():
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
@require_auth
def dashboard():
    user_id = session['user_id']
    role = session['role']
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Get user's servers
    if role == 'owner' or role == 'admin':
        cursor.execute('SELECT * FROM servers ORDER BY created_at DESC LIMIT 10')
    else:
        cursor.execute('SELECT * FROM servers WHERE owner_id = ? ORDER BY created_at DESC', (user_id,))
    servers = cursor.fetchall()
    
    # Get stats
    sys_stats = get_system_stats()
    db_stats = get_db_stats()
    
    # Get recent activity
    if role == 'owner':
        cursor.execute('''
            SELECT al.*, u.username 
            FROM activity_logs al 
            LEFT JOIN users u ON al.user_id = u.id 
            ORDER BY al.created_at DESC LIMIT 20
        ''')
    else:
        cursor.execute('''
            SELECT al.*, u.username 
            FROM activity_logs al 
            LEFT JOIN users u ON al.user_id = u.id 
            WHERE al.user_id = ? OR al.server_id IN (SELECT id FROM servers WHERE owner_id = ?)
            ORDER BY al.created_at DESC LIMIT 20
        ''', (user_id, user_id))
    activities = cursor.fetchall()
    
    # Get notifications
    cursor.execute('SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT 10', (user_id,))
    notifications = cursor.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html',
                         servers=servers,
                         sys_stats=sys_stats,
                         db_stats=db_stats,
                         activities=activities,
                         notifications=notifications)

@app.route('/servers')
@require_auth
def servers_list():
    user_id = session['user_id']
    role = session['role']
    
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if role == 'owner' or role == 'admin':
        cursor.execute('SELECT s.*, u.username as owner_name FROM servers s LEFT JOIN users u ON s.owner_id = u.id ORDER BY s.created_at DESC')
    else:
        cursor.execute('''
            SELECT s.*, u.username as owner_name 
            FROM servers s 
            LEFT JOIN users u ON s.owner_id = u.id 
            WHERE s.owner_id = ?
            ORDER BY s.created_at DESC
        ''', (user_id,))
    
    servers = cursor.fetchall()
    conn.close()
    
    return render_template('servers.html', servers=servers)

@app.route('/server/<int:server_id>')
@require_auth
@server_access_required
def server_view(server_id, **kwargs):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('SELECT s.*, u.username as owner_name FROM servers s LEFT JOIN users u ON s.owner_id = u.id WHERE s.id = ?', (server_id,))
    server = cursor.fetchone()
    
    if not server:
        abort(404)
    
    # Get server users
    cursor.execute('''
        SELECT su.*, u.username, u.email 
        FROM server_users su 
        JOIN users u ON su.user_id = u.id 
        WHERE su.server_id = ?
    ''', (server_id,))
    server_users = cursor.fetchall()
    
    # Get backups
    cursor.execute('SELECT * FROM backups WHERE server_id = ? ORDER BY created_at DESC', (server_id,))
    backups = cursor.fetchall()
    
    # Get schedules
    cursor.execute('SELECT * FROM schedules WHERE server_id = ? ORDER BY created_at DESC', (server_id,))
    schedules = cursor.fetchall()
    
    # Get databases
    cursor.execute('SELECT * FROM databases WHERE server_id = ? ORDER BY created_at DESC', (server_id,))
    databases = cursor.fetchall()
    
    # Get activity
    cursor.execute('SELECT * FROM activity_logs WHERE server_id = ? ORDER BY created_at DESC LIMIT 50', (server_id,))
    activities = cursor.fetchall()
    
    conn.close()
    
    return render_template('server_view.html',
                         server=server,
                         server_users=server_users,
                         backups=backups,
                         schedules=schedules,
                         databases=databases,
                         activities=activities,
                         runtimes=RUNTIMES)

# endregion

# region ==================== SERVER MANAGEMENT API ====================
@app.route('/api/server/<int:server_id>/start', methods=['POST'])
@require_auth
def server_start(server_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM servers WHERE id = ?', (server_id,))
        server = cursor.fetchone()
        conn.close()
        
        if not server:
            return jsonify({'error': 'Server not found'}), 404
        
        if server['status'] == 'running':
            return jsonify({'status': 'already_running'})
        
        sdir = ensure_server_dir(server_id)
        runtime = RUNTIMES.get(server['runtime'], RUNTIMES['python'])
        
        # Build startup command
        cmd = server['startup_cmd'] or runtime['default_cmd']
        env_vars = json.loads(server['env_vars'] or '{}')
        
        # Find main file
        main_file = 'main' + runtime['extensions'][0]
        for ext in runtime['extensions']:
            test_file = os.path.join(sdir, 'main' + ext)
            if os.path.exists(test_file):
                main_file = 'main' + ext
                break
        
        cmd = cmd.format(main_file=main_file, port=server['port'], dir=sdir)
        
        # Prepare environment
        env = os.environ.copy()
        env.update(env_vars)
        env['SERVER_ID'] = str(server_id)
        env['SERVER_PORT'] = str(server['port'])
        env['SERVER_DIR'] = sdir
        
        # Start process
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE servers SET status = 'starting' WHERE id = ?", (server_id,))
        conn.commit()
        conn.close()
        
        def run_server():
            try:
                if sys.platform == 'win32':
                    proc = subprocess.Popen(
                        cmd, cwd=sdir, env=env,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        stdin=subprocess.PIPE, text=True, shell=True,
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                    )
                else:
                    proc = subprocess.Popen(
                        cmd, cwd=sdir, env=env,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        stdin=subprocess.PIPE, text=True, shell=True,
                        preexec_fn=os.setsid
                    )
                
                server_processes[server_id] = proc
                
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('UPDATE servers SET status = ?, pid = ?, started_at = CURRENT_TIMESTAMP WHERE id = ?',
                              ('running', proc.pid, server_id))
                conn.commit()
                conn.close()
                
                # Stream output
                for line in proc.stdout:
                    socketio.emit('console_output', {
                        'server_id': server_id,
                        'line': line.rstrip()
                    }, room=f'server_{server_id}')
                
                proc.wait()
                
                # Process ended
                if server_id in server_processes:
                    del server_processes[server_id]
                
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE servers 
                    SET status = 'stopped', pid = NULL, stopped_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                ''', (server_id,))
                conn.commit()
                conn.close()
                
                socketio.emit('status_change', {
                    'server_id': server_id,
                    'status': 'stopped'
                }, room=f'server_{server_id}')
                
            except Exception as e:
                logging.error(f"Server {server_id} error: {e}")
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE servers 
                    SET status = 'crashed', crash_count = crash_count + 1, last_crash = CURRENT_TIMESTAMP 
                    WHERE id = ?
                ''', (server_id,))
                conn.commit()
                conn.close()
        
        thread = threading.Thread(target=run_server, daemon=True)
        thread.start()
        
        log_activity(session['user_id'], 'server_start', f"Started server {server['name']}", server_id)
        
        return jsonify({'status': 'starting'})
        
    except Exception as e:
        logging.error(f"Start server error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/stop', methods=['POST'])
@require_auth
def server_stop(server_id):
    try:
        if server_id in server_processes:
            proc = server_processes[server_id]
            try:
                if sys.platform == 'win32':
                    proc.terminate()
                else:
                    import signal
                    os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except:
                proc.kill()
            
            del server_processes[server_id]
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE servers 
            SET status = 'stopped', pid = NULL, stopped_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (server_id,))
        conn.commit()
        conn.close()
        
        socketio.emit('status_change', {
            'server_id': server_id,
            'status': 'stopped'
        }, room=f'server_{server_id}')
        
        log_activity(session['user_id'], 'server_stop', f"Stopped server {server_id}", server_id)
        
        return jsonify({'status': 'stopped'})
        
    except Exception as e:
        logging.error(f"Stop server error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/restart', methods=['POST'])
@require_auth
def server_restart(server_id):
    server_stop(server_id)
    time.sleep(1)
    return server_start(server_id)

@app.route('/api/server/<int:server_id>/kill', methods=['POST'])
@require_auth
def server_kill(server_id):
    try:
        if server_id in server_processes:
            proc = server_processes[server_id]
            proc.kill()
            del server_processes[server_id]
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE servers 
            SET status = 'stopped', pid = NULL, stopped_at = CURRENT_TIMESTAMP 
            WHERE id = ?
        ''', (server_id,))
        conn.commit()
        conn.close()
        
        socketio.emit('status_change', {
            'server_id': server_id,
            'status': 'stopped'
        }, room=f'server_{server_id}')
        
        log_activity(session['user_id'], 'server_kill', f"Killed server {server_id}", server_id)
        
        return jsonify({'status': 'killed'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/command', methods=['POST'])
@require_auth
def server_command(server_id):
    try:
        data = request.get_json() or {}
        cmd = data.get('command', '')
        
        if server_id in server_processes:
            proc = server_processes[server_id]
            proc.stdin.write(cmd + '\n')
            proc.stdin.flush()
        
        log_activity(session['user_id'], 'console_command', f"Command: {cmd}", server_id)
        
        return jsonify({'status': 'sent'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== SERVER CRUD ====================
@app.route('/server/create', methods=['GET', 'POST'])
@require_auth
@require_role('owner', 'admin')
def server_create():
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            owner_id = int(request.form.get('owner_id'))
            runtime = request.form.get('runtime')
            ram = int(request.form.get('ram', 512))
            cpu = int(request.form.get('cpu', 50))
            disk = int(request.form.get('disk', 1024))
            port = int(request.form.get('port', 8000))
            startup_cmd = request.form.get('startup_cmd', '').strip()
            env_vars = request.form.get('env_vars', '{}').strip()
            description = request.form.get('description', '').strip()
            
            if not name or not runtime or runtime not in RUNTIMES:
                flash(t('error_occurred'), 'error')
                return redirect(url_for('server_create'))
            
            conn = db.get_connection()
            cursor = conn.cursor()
            
            # Check port availability
            cursor.execute('SELECT id FROM servers WHERE port = ?', (port,))
            if cursor.fetchone():
                flash('Port already in use', 'error')
                conn.close()
                return redirect(url_for('server_create'))
            
            runtime_data = RUNTIMES[runtime]
            default_cmd = startup_cmd or runtime_data['default_cmd']
            
            cursor.execute('''
                INSERT INTO servers 
                (name, owner_id, runtime, ram, cpu, disk, port, startup_cmd, env_vars, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (name, owner_id, runtime, ram, cpu, disk, port, default_cmd, env_vars, description))
            
            server_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            # Create server directory
            ensure_server_dir(server_id)
            
            # Create default main file
            sdir = get_server_dir(server_id)
            ext = runtime_data['extensions'][0]
            main_file = os.path.join(sdir, f'main{ext}')
            
            if runtime == 'python':
                with open(main_file, 'w') as f:
                    f.write(f'''#!/usr/bin/env python3
# {name} - Python Server
import os
import sys

PORT = {port}

def main():
    print(f"Starting {{__file__}} on port {{PORT}}")
    print("Server is running...")
    print("Press Ctrl+C to stop")
    try:
        while True:
            line = input("> ")
            if line.lower() in ('exit', 'quit'):
                break
            print(f"Echo: {{line}}")
    except (EOFError, KeyboardInterrupt):
        pass
    print("Server stopped.")

if __name__ == '__main__':
    main()
''')
            elif runtime == 'php':
                with open(main_file, 'w') as f:
                    f.write(f'''<?php
// {name} - PHP Server
echo "PHP Server starting on port {port}...\\n";
echo "Server is running\\n";
while (true) {{
    $line = trim(fgets(STDIN));
    if ($line === 'exit' || $line === 'quit') break;
    echo "Echo: $line\\n";
}}
echo "Server stopped.\\n";
''')
            elif runtime == 'nodejs':
                with open(main_file, 'w') as f:
                    f.write(f'''// {name} - Node.js Server
const PORT = {port};
console.log(`Node.js Server starting on port ${{PORT}}...`);
console.log("Server is running");

const readline = require('readline');
const rl = readline.createInterface({{
    input: process.stdin,
    output: process.stdout,
    prompt: '> '
}});

rl.prompt();
rl.on('line', (line) => {{
    if (line.trim() === 'exit' || line.trim() === 'quit') {{
        rl.close();
        return;
    }}
    console.log(`Echo: ${{line.trim()}}`);
    rl.prompt();
}});

rl.on('close', () => {{
    console.log('Server stopped.');
    process.exit(0);
}});
''')
            
            log_activity(session['user_id'], 'server_create', f"Created server {name}", server_id)
            flash(t('server_created'), 'success')
            return redirect(url_for('server_view', server_id=server_id))
            
        except Exception as e:
            logging.error(f"Create server error: {e}")
            flash(t('error_occurred'), 'error')
    
    # GET - show form
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username FROM users WHERE status = ? ORDER BY username', ('active',))
    users = cursor.fetchall()
    conn.close()
    
    return render_template('server_form.html', users=users, runtimes=RUNTIMES, server=None)

@app.route('/server/<int:server_id>/edit', methods=['GET', 'POST'])
@require_auth
@server_access_required
def server_edit(server_id, **kwargs):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        try:
            name = request.form.get('name', '').strip()
            startup_cmd = request.form.get('startup_cmd', '').strip()
            env_vars = request.form.get('env_vars', '{}').strip()
            description = request.form.get('description', '').strip()
            ram = int(request.form.get('ram', 512))
            cpu = int(request.form.get('cpu', 50))
            disk = int(request.form.get('disk', 1024))
            
            cursor.execute('''
                UPDATE servers 
                SET name = ?, startup_cmd = ?, env_vars = ?, description = ?, ram = ?, cpu = ?, disk = ?
                WHERE id = ?
            ''', (name, startup_cmd, env_vars, description, ram, cpu, disk, server_id))
            
            conn.commit()
            log_activity(session['user_id'], 'server_edit', f"Edited server {name}", server_id)
            flash(t('settings_saved'), 'success')
            return redirect(url_for('server_view', server_id=server_id))
            
        except Exception as e:
            logging.error(f"Edit server error: {e}")
            flash(t('error_occurred'), 'error')
    
    cursor.execute('SELECT * FROM servers WHERE id = ?', (server_id,))
    server = cursor.fetchone()
    
    cursor.execute('SELECT id, username FROM users WHERE status = ?', ('active',))
    users = cursor.fetchall()
    conn.close()
    
    if not server:
        abort(404)
    
    return render_template('server_form.html', server=server, users=users, runtimes=RUNTIMES)

@app.route('/api/server/<int:server_id>/delete', methods=['POST'])
@require_auth
@require_role('owner', 'admin')
def server_delete(server_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM servers WHERE id = ?', (server_id,))
        server = cursor.fetchone()
        
        if not server:
            return jsonify({'error': 'Not found'}), 404
        
        # Stop if running
        if server_id in server_processes:
            server_processes[server_id].kill()
            del server_processes[server_id]
        
        # Delete server directory
        sdir = get_server_dir(server_id)
        if os.path.exists(sdir):
            shutil.rmtree(sdir, ignore_errors=True)
        
        cursor.execute('DELETE FROM servers WHERE id = ?', (server_id,))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'server_delete', f"Deleted server {server['name']}", server_id)
        flash(t('server_deleted'), 'success')
        return jsonify({'status': 'deleted'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== FILE MANAGER ====================
@app.route('/server/<int:server_id>/files')
@require_auth
@server_access_required
def server_files(server_id, **kwargs):
    path = request.args.get('path', '')
    sdir = get_server_dir(server_id)
    current_dir = os.path.join(sdir, path) if path else sdir
    current_dir = os.path.normpath(current_dir)
    
    # Security check
    if not current_dir.startswith(sdir):
        current_dir = sdir
        path = ''
    
    files = []
    try:
        items = os.listdir(current_dir)
        for item in sorted(items):
            full_path = os.path.join(current_dir, item)
            rel_path = os.path.relpath(full_path, sdir)
            stat = os.stat(full_path)
            
            files.append({
                'name': item,
                'path': rel_path,
                'is_directory': os.path.isdir(full_path),
                'size': stat.st_size if not os.path.isdir(full_path) else 0,
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
            })
    except OSError:
        pass
    
    return render_template('files.html', 
                         server_id=server_id, 
                         files=files, 
                         current_path=path,
                         parent_path=os.path.dirname(path) if path else '')

@app.route('/api/server/<int:server_id>/files/upload', methods=['POST'])
@require_auth
def file_upload(server_id):
    try:
        path = request.form.get('path', '')
        sdir = get_server_dir(server_id)
        target_dir = os.path.join(sdir, path) if path else sdir
        target_dir = os.path.normpath(target_dir)
        
        if not target_dir.startswith(sdir):
            return jsonify({'error': 'Invalid path'}), 400
        
        uploaded = []
        for key in request.files:
            file = request.files[key]
            if file.filename:
                filename = secure_filename(file.filename)
                file.save(os.path.join(target_dir, filename))
                uploaded.append(filename)
        
        log_activity(session['user_id'], 'file_upload', f"Uploaded {', '.join(uploaded)}", server_id)
        return jsonify({'status': 'success', 'files': uploaded})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/new', methods=['POST'])
@require_auth
def file_new(server_id):
    try:
        data = request.get_json()
        path = data.get('path', '')
        name = data.get('name', '')
        is_dir = data.get('is_directory', False)
        
        sdir = get_server_dir(server_id)
        target = os.path.join(sdir, path, name) if path else os.path.join(sdir, name)
        target = os.path.normpath(target)
        
        if not target.startswith(sdir):
            return jsonify({'error': 'Invalid path'}), 400
        
        if is_dir:
            os.makedirs(target, exist_ok=True)
        else:
            Path(target).touch()
        
        return jsonify({'status': 'created'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/read', methods=['GET'])
@require_auth
def file_read(server_id):
    try:
        filepath = request.args.get('path', '')
        sdir = get_server_dir(server_id)
        full_path = os.path.join(sdir, filepath)
        full_path = os.path.normpath(full_path)
        
        if not full_path.startswith(sdir) or not os.path.isfile(full_path):
            return jsonify({'error': 'File not found'}), 404
        
        # Check file size
        size = os.path.getsize(full_path)
        if size > 10 * 1024 * 1024:  # 10MB limit for editor
            return jsonify({'error': 'File too large for editor', 'size': size}), 400
        
        with open(full_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        
        # Detect language for Monaco
        ext = os.path.splitext(filepath)[1].lower()
        lang_map = {
            '.py': 'python', '.php': 'php', '.js': 'javascript',
            '.html': 'html', '.css': 'css', '.json': 'json',
            '.xml': 'xml', '.sql': 'sql', '.md': 'markdown',
            '.txt': 'plaintext', '.yml': 'yaml', '.yaml': 'yaml'
        }
        
        return jsonify({
            'content': content,
            'language': lang_map.get(ext, 'plaintext'),
            'size': size
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/save', methods=['POST'])
@require_auth
def file_save(server_id):
    try:
        data = request.get_json()
        filepath = data.get('path', '')
        content = data.get('content', '')
        
        sdir = get_server_dir(server_id)
        full_path = os.path.join(sdir, filepath)
        full_path = os.path.normpath(full_path)
        
        if not full_path.startswith(sdir):
            return jsonify({'error': 'Invalid path'}), 400
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        log_activity(session['user_id'], 'file_edit', f"Edited {filepath}", server_id)
        return jsonify({'status': 'saved'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/delete', methods=['POST'])
@require_auth
def file_delete(server_id):
    try:
        data = request.get_json()
        paths = data.get('paths', [])
        
        sdir = get_server_dir(server_id)
        deleted = []
        
        for filepath in paths:
            full_path = os.path.join(sdir, filepath)
            full_path = os.path.normpath(full_path)
            
            if full_path.startswith(sdir) and os.path.exists(full_path):
                if os.path.isdir(full_path):
                    shutil.rmtree(full_path)
                else:
                    os.remove(full_path)
                deleted.append(filepath)
        
        log_activity(session['user_id'], 'file_delete', f"Deleted {', '.join(deleted)}", server_id)
        return jsonify({'status': 'deleted', 'files': deleted})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/rename', methods=['POST'])
@require_auth
def file_rename(server_id):
    try:
        data = request.get_json()
        old_path = data.get('old_path', '')
        new_name = data.get('new_name', '')
        
        sdir = get_server_dir(server_id)
        full_old = os.path.join(sdir, old_path)
        full_old = os.path.normpath(full_old)
        
        if not full_old.startswith(sdir):
            return jsonify({'error': 'Invalid path'}), 400
        
        parent = os.path.dirname(full_old)
        full_new = os.path.join(parent, secure_filename(new_name))
        
        os.rename(full_old, full_new)
        
        return jsonify({'status': 'renamed'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/zip', methods=['POST'])
@require_auth
def file_zip(server_id):
    try:
        data = request.get_json()
        paths = data.get('paths', [])
        zip_name = data.get('zip_name', 'archive.zip')
        
        sdir = get_server_dir(server_id)
        zip_path = os.path.join(sdir, zip_name)
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for filepath in paths:
                full_path = os.path.join(sdir, filepath)
                full_path = os.path.normpath(full_path)
                if full_path.startswith(sdir) and os.path.exists(full_path):
                    if os.path.isfile(full_path):
                        zf.write(full_path, os.path.basename(filepath))
                    else:
                        for root, dirs, files in os.walk(full_path):
                            for file in files:
                                fp = os.path.join(root, file)
                                arcname = os.path.relpath(fp, sdir)
                                zf.write(fp, arcname)
        
        return jsonify({'status': 'zipped', 'file': zip_name})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/unzip', methods=['POST'])
@require_auth
def file_unzip(server_id):
    try:
        data = request.get_json()
        filepath = data.get('path', '')
        
        sdir = get_server_dir(server_id)
        full_path = os.path.join(sdir, filepath)
        full_path = os.path.normpath(full_path)
        
        if not full_path.startswith(sdir) or not os.path.isfile(full_path):
            return jsonify({'error': 'File not found'}), 404
        
        extract_dir = os.path.splitext(full_path)[0]
        os.makedirs(extract_dir, exist_ok=True)
        
        with zipfile.ZipFile(full_path, 'r') as zf:
            zf.extractall(extract_dir)
        
        return jsonify({'status': 'unzipped', 'dir': os.path.relpath(extract_dir, sdir)})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/files/download')
@require_auth
def file_download(server_id):
    try:
        filepath = request.args.get('path', '')
        sdir = get_server_dir(server_id)
        full_path = os.path.join(sdir, filepath)
        full_path = os.path.normpath(full_path)
        
        if not full_path.startswith(sdir) or not os.path.exists(full_path):
            abort(404)
        
        if os.path.isdir(full_path):
            # Create temporary zip
            import tempfile
            zip_fd, zip_path = tempfile.mkstemp(suffix='.zip')
            os.close(zip_fd)
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, dirs, files in os.walk(full_path):
                    for file in files:
                        fp = os.path.join(root, file)
                        arcname = os.path.relpath(fp, sdir)
                        zf.write(fp, arcname)
            
            return send_file(zip_path, as_attachment=True, 
                           download_name=os.path.basename(filepath) + '.zip',
                           mimetype='application/zip')
        
        return send_file(full_path, as_attachment=True)
        
    except Exception as e:
        abort(500)

# endregion

# region ==================== DATABASE MANAGEMENT ====================
@app.route('/api/server/<int:server_id>/databases', methods=['GET', 'POST'])
@require_auth
def server_databases(server_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            name = data.get('name', '').strip()
            db_type = data.get('type', 'sqlite')
            
            cursor.execute('INSERT INTO databases (server_id, name, db_type) VALUES (?, ?, ?)',
                          (server_id, name, db_type))
            conn.commit()
            
            # Create actual SQLite DB
            if db_type == 'sqlite':
                sdir = get_server_dir(server_id)
                db_path = os.path.join(sdir, f'{name}.db')
                sqlite3.connect(db_path).close()
            
            log_activity(session['user_id'], 'database_create', f"Created database {name}", server_id)
            conn.close()
            return jsonify({'status': 'created'})
            
        except Exception as e:
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    cursor.execute('SELECT * FROM databases WHERE server_id = ?', (server_id,))
    databases = cursor.fetchall()
    conn.close()
    return jsonify([dict(d) for d in databases])

@app.route('/api/server/<int:server_id>/databases/<int:db_id>/delete', methods=['POST'])
@require_auth
def database_delete(server_id, db_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM databases WHERE id = ? AND server_id = ?', (db_id, server_id))
        db_row = cursor.fetchone()
        
        if db_row:
            cursor.execute('DELETE FROM databases WHERE id = ?', (db_id,))
            conn.commit()
        conn.close()
        
        return jsonify({'status': 'deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== SCHEDULES (CRON) ====================
@app.route('/api/server/<int:server_id>/schedules', methods=['GET', 'POST'])
@require_auth
def server_schedules(server_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        try:
            data = request.get_json()
            name = data.get('name', '').strip()
            cron = data.get('cron_expression', '').strip()
            action = data.get('action', 'command')
            payload = data.get('payload', '')
            
            cursor.execute('''
                INSERT INTO schedules (server_id, name, cron_expression, action, payload)
                VALUES (?, ?, ?, ?, ?)
            ''', (server_id, name, cron, action, payload))
            conn.commit()
            conn.close()
            
            log_activity(session['user_id'], 'schedule_create', f"Created schedule {name}", server_id)
            return jsonify({'status': 'created'})
            
        except Exception as e:
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    cursor.execute('SELECT * FROM schedules WHERE server_id = ?', (server_id,))
    schedules = cursor.fetchall()
    conn.close()
    return jsonify([dict(s) for s in schedules])

@app.route('/api/server/<int:server_id>/schedules/<int:schedule_id>', methods=['PUT', 'DELETE'])
@require_auth
def schedule_modify(server_id, schedule_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'DELETE':
        cursor.execute('DELETE FROM schedules WHERE id = ? AND server_id = ?', (schedule_id, server_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'deleted'})
    
    elif request.method == 'PUT':
        data = request.get_json()
        cursor.execute('''
            UPDATE schedules 
            SET name = ?, cron_expression = ?, action = ?, payload = ?, is_enabled = ?
            WHERE id = ? AND server_id = ?
        ''', (data.get('name'), data.get('cron_expression'), data.get('action'),
              data.get('payload'), data.get('is_enabled', 1), schedule_id, server_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'updated'})
    
    conn.close()
    return jsonify({'error': 'Invalid method'}), 400

# endregion

# region ==================== BACKUP MANAGEMENT ====================
@app.route('/api/server/<int:server_id>/backups', methods=['GET', 'POST'])
@require_auth
def server_backups(server_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        try:
            data = request.get_json() or {}
            name = data.get('name', f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
            
            sdir = get_server_dir(server_id)
            backup_path = os.path.join(BACKUPS_DIR, f'server_{server_id}_{name}.zip')
            
            # Create zip backup
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, dirs, files in os.walk(sdir):
                    for file in files:
                        fp = os.path.join(root, file)
                        arcname = os.path.relpath(fp, sdir)
                        zf.write(fp, arcname)
            
            size = os.path.getsize(backup_path)
            
            cursor.execute('''
                INSERT INTO backups (server_id, name, path, size, is_auto)
                VALUES (?, ?, ?, ?, ?)
            ''', (server_id, name, backup_path, size, data.get('is_auto', 0)))
            conn.commit()
            conn.close()
            
            log_activity(session['user_id'], 'backup_create', f"Created backup {name}", server_id)
            return jsonify({'status': 'created', 'name': name, 'size': size})
            
        except Exception as e:
            conn.close()
            return jsonify({'error': str(e)}), 500
    
    cursor.execute('SELECT * FROM backups WHERE server_id = ? ORDER BY created_at DESC', (server_id,))
    backups = cursor.fetchall()
    conn.close()
    return jsonify([dict(b) for b in backups])

@app.route('/api/server/<int:server_id>/backups/<int:backup_id>/restore', methods=['POST'])
@require_auth
def backup_restore(server_id, backup_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM backups WHERE id = ? AND server_id = ?', (backup_id, server_id))
        backup = cursor.fetchone()
        conn.close()
        
        if not backup or not os.path.exists(backup['path']):
            return jsonify({'error': 'Backup not found'}), 404
        
        # Stop server if running
        if server_id in server_processes:
            server_processes[server_id].kill()
            del server_processes[server_id]
        
        sdir = get_server_dir(server_id)
        
        # Clear current directory
        for item in os.listdir(sdir):
            item_path = os.path.join(sdir, item)
            if os.path.isdir(item_path):
                shutil.rmtree(item_path)
            else:
                os.remove(item_path)
        
        # Extract backup
        with zipfile.ZipFile(backup['path'], 'r') as zf:
            zf.extractall(sdir)
        
        log_activity(session['user_id'], 'backup_restore', f"Restored backup {backup['name']}", server_id)
        return jsonify({'status': 'restored'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/backups/<int:backup_id>/delete', methods=['POST'])
@require_auth
def backup_delete(server_id, backup_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT path FROM backups WHERE id = ? AND server_id = ?', (backup_id, server_id))
        backup = cursor.fetchone()
        
        if backup and os.path.exists(backup['path']):
            os.remove(backup['path'])
        
        cursor.execute('DELETE FROM backups WHERE id = ?', (backup_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/server/<int:server_id>/backups/<int:backup_id>/download')
@require_auth
def backup_download(server_id, backup_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM backups WHERE id = ? AND server_id = ?', (backup_id, server_id))
        backup = cursor.fetchone()
        conn.close()
        
        if not backup or not os.path.exists(backup['path']):
            abort(404)
        
        return send_file(backup['path'], as_attachment=True, 
                        download_name=os.path.basename(backup['path']))
    except Exception as e:
        abort(500)

# endregion

# region ==================== USER MANAGEMENT ====================
@app.route('/users')
@require_auth
@require_role('owner', 'admin')
def users_list():
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if session['role'] == 'owner':
        cursor.execute('SELECT * FROM users ORDER BY created_at DESC')
    else:
        cursor.execute('SELECT * FROM users WHERE role = ? ORDER BY created_at DESC', ('user',))
    
    users = cursor.fetchall()
    conn.close()
    
    return render_template('users.html', users=users)

@app.route('/user/create', methods=['GET', 'POST'])
@require_auth
@require_role('owner', 'admin')
def user_create():
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            email = request.form.get('email', '').strip()
            role = request.form.get('role', 'user')
            max_servers = int(request.form.get('max_servers', 1))
            max_ram = int(request.form.get('max_ram', 512))
            max_cpu = int(request.form.get('max_cpu', 50))
            max_disk = int(request.form.get('max_disk', 1024))
            max_databases = int(request.form.get('max_databases', 1))
            max_backups = int(request.form.get('max_backups', 2))
            max_ports = int(request.form.get('max_ports', 1))
            max_users = int(request.form.get('max_users', 0))
            expires_at = request.form.get('expires_at') or None
            
            if not username or not password or not email:
                flash('All fields are required', 'error')
                return redirect(url_for('user_create'))
            
            # Admin can only create users, not owners or admins
            if session['role'] == 'admin' and role != 'user':
                role = 'user'
            
            hashed_pw = generate_password_hash(password)
            
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users 
                (username, password, email, role, max_servers, max_ram, max_cpu, max_disk,
                 max_databases, max_backups, max_ports, max_users, expires_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (username, hashed_pw, email, role, max_servers, max_ram, max_cpu, max_disk,
                  max_databases, max_backups, max_ports, max_users, expires_at))
            conn.commit()
            conn.close()
            
            log_activity(session['user_id'], 'user_create', f"Created user {username}")
            flash(t('user_created'), 'success')
            return redirect(url_for('users_list'))
            
        except sqlite3.IntegrityError:
            flash('Username or email already exists', 'error')
        except Exception as e:
            logging.error(f"Create user error: {e}")
            flash(t('error_occurred'), 'error')
    
    return render_template('user_form.html', user=None)

@app.route('/user/<int:user_id>/edit', methods=['GET', 'POST'])
@require_auth
@require_role('owner', 'admin')
def user_edit(user_id):
    conn = db.get_connection()
    cursor = conn.cursor()
    
    if request.method == 'POST':
        try:
            email = request.form.get('email', '').strip()
            role = request.form.get('role', 'user')
            status = request.form.get('status', 'active')
            max_servers = int(request.form.get('max_servers', 1))
            max_ram = int(request.form.get('max_ram', 512))
            max_cpu = int(request.form.get('max_cpu', 50))
            max_disk = int(request.form.get('max_disk', 1024))
            max_databases = int(request.form.get('max_databases', 1))
            max_backups = int(request.form.get('max_backups', 2))
            max_ports = int(request.form.get('max_ports', 1))
            max_users = int(request.form.get('max_users', 0))
            expires_at = request.form.get('expires_at') or None
            
            # Admin cannot edit owners or other admins
            if session['role'] == 'admin':
                cursor.execute('SELECT role FROM users WHERE id = ?', (user_id,))
                target = cursor.fetchone()
                if target and target['role'] in ('owner', 'admin'):
                    flash('Cannot edit this user', 'error')
                    conn.close()
                    return redirect(url_for('users_list'))
                role = 'user'
            
            # Owner cannot be downgraded by non-owner
            if role != 'owner' and user_id == session['user_id']:
                flash('Cannot change your own owner role', 'error')
                conn.close()
                return redirect(url_for('users_list'))
            
            cursor.execute('''
                UPDATE users SET 
                email = ?, role = ?, status = ?, max_servers = ?, max_ram = ?, max_cpu = ?,
                max_disk = ?, max_databases = ?, max_backups = ?, max_ports = ?, max_users = ?, expires_at = ?
                WHERE id = ?
            ''', (email, role, status, max_servers, max_ram, max_cpu, max_disk,
                  max_databases, max_backups, max_ports, max_users, expires_at, user_id))
            
            # Update password if provided
            password = request.form.get('password', '')
            if password:
                cursor.execute('UPDATE users SET password = ? WHERE id = ?',
                              (generate_password_hash(password), user_id))
            
            conn.commit()
            conn.close()
            
            log_activity(session['user_id'], 'user_edit', f"Edited user {user_id}")
            flash(t('settings_saved'), 'success')
            return redirect(url_for('users_list'))
            
        except Exception as e:
            logging.error(f"Edit user error: {e}")
            flash(t('error_occurred'), 'error')
    
    cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    
    if not user:
        abort(404)
    
    return render_template('user_form.html', user=user)

@app.route('/api/user/<int:user_id>/delete', methods=['POST'])
@require_auth
@require_role('owner')
def user_delete(user_id):
    try:
        if user_id == session['user_id']:
            return jsonify({'error': 'Cannot delete yourself'}), 400
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT username FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Delete user's servers directories
        cursor.execute('SELECT id FROM servers WHERE owner_id = ?', (user_id,))
        servers = cursor.fetchall()
        for s in servers:
            sdir = get_server_dir(s['id'])
            if os.path.exists(sdir):
                shutil.rmtree(sdir, ignore_errors=True)
        
        cursor.execute('DELETE FROM users WHERE id = ?', (user_id,))
        conn.commit()
        conn.close()
        
        log_activity(session['user_id'], 'user_delete', f"Deleted user {user['username']}")
        flash(t('user_deleted'), 'success')
        return jsonify({'status': 'deleted'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion


# region ==================== STATUS PAGE ====================
@app.route('/status')
def status_page():
    """Public status page"""
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM servers ORDER BY created_at DESC')
    servers = cursor.fetchall()
    conn.close()
    
    # Calculate overall status
    total = len(servers)
    online = sum(1 for s in servers if s['status'] == 'running')
    offline = sum(1 for s in servers if s['status'] == 'stopped')
    issues = sum(1 for s in servers if s['status'] in ('crashed', 'starting', 'stopping'))
    
    sys_stats = get_system_stats()
    db_stats = get_db_stats()
    
    return render_template('status_page.html',
                         servers=servers,
                         total=total,
                         online=online,
                         offline=offline,
                         issues=issues,
                         sys_stats=sys_stats,
                         db_stats=db_stats)

@app.route('/api/status')
def api_status():
    """API endpoint for status page (AJAX refresh)"""
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id, name, status, cpu, ram, port, started_at FROM servers')
    servers = cursor.fetchall()
    conn.close()
    
    sys_stats = get_system_stats()
    
    return jsonify({
        'servers': [dict(s) for s in servers],
        'system': sys_stats,
        'timestamp': datetime.now().isoformat()
    })

# endregion

# region ==================== SETTINGS & ADMIN ====================
@app.route('/settings')
@require_auth
def settings_page():
    conn = db.get_connection()
    cursor = conn.cursor()
    
    # Get all settings
    cursor.execute('SELECT * FROM settings ORDER BY key')
    all_settings = cursor.fetchall()
    
    # Get user settings
    cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user = cursor.fetchone()
    
    # Get Telegram settings
    cursor.execute('SELECT * FROM telegram_settings LIMIT 1')
    telegram = cursor.fetchone()
    
    conn.close()
    
    return render_template('settings.html',
                         settings=all_settings,
                         user=user,
                         telegram=telegram,
                         runtimes=RUNTIMES,
                         themes=THEMES)

@app.route('/settings/save', methods=['POST'])
@require_auth
def settings_save():
    try:
        # System settings
        site_name = request.form.get('site_name')
        site_url = request.form.get('site_url')
        maintenance_mode = request.form.get('maintenance_mode', '0')
        maintenance_message = request.form.get('maintenance_message', '')
        default_language = request.form.get('default_language', 'ar')
        default_theme = request.form.get('default_theme', 'dark')
        session_timeout = request.form.get('session_timeout', '3600')
        
        if site_name:
            set_setting('site_name', site_name)
        if site_url:
            set_setting('site_url', site_url)
        set_setting('maintenance_mode', maintenance_mode)
        set_setting('maintenance_message', maintenance_message)
        set_setting('default_language', default_language)
        set_setting('default_theme', default_theme)
        set_setting('session_timeout', session_timeout)
        
        # User settings
        language = request.form.get('language')
        theme = request.form.get('theme')
        
        if language or theme:
            conn = db.get_connection()
            cursor = conn.cursor()
            if language:
                cursor.execute('UPDATE users SET language = ? WHERE id = ?', (language, session['user_id']))
                session['language'] = language
            if theme:
                cursor.execute('UPDATE users SET theme = ? WHERE id = ?', (theme, session['user_id']))
                session['theme'] = theme
            conn.commit()
            conn.close()
        
        flash(t('settings_saved'), 'success')
        
    except Exception as e:
        logging.error(f"Save settings error: {e}")
        flash(t('error_occurred'), 'error')
    
    return redirect(url_for('settings_page'))

@app.route('/settings/system', methods=['POST'])
@require_auth
@require_role('owner')
def system_settings_save():
    try:
        data = request.get_json() or request.form
        
        set_setting('site_name', data.get('site_name', 'NestPanel'))
        set_setting('site_url', data.get('site_url', ''))
        set_setting('maintenance_mode', '1' if data.get('maintenance_mode') else '0')
        set_setting('maintenance_message', data.get('maintenance_message', ''))
        set_setting('default_language', data.get('default_language', 'ar'))
        set_setting('default_theme', data.get('default_theme', 'dark'))
        set_setting('registration_enabled', '1' if data.get('registration_enabled') else '0')
        set_setting('api_enabled', '1' if data.get('api_enabled') else '0')
        set_setting('session_timeout', str(data.get('session_timeout', 3600)))
        set_setting('login_attempts_limit', str(data.get('login_attempts_limit', 5)))
        set_setting('rate_limit_requests', str(data.get('rate_limit_requests', 100)))
        set_setting('log_retention_days', str(data.get('log_retention_days', 30)))
        
        return jsonify({'status': 'saved'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== API MANAGEMENT ====================
@app.route('/api/keys', methods=['GET', 'POST'])
@require_auth
@require_role('owner')
def api_keys():
    if request.method == 'POST':
        try:
            data = request.get_json()
            name = data.get('name', 'API Key')
            permissions = data.get('permissions', 'read')
            rate_limit = int(data.get('rate_limit', 60))
            expires_at = data.get('expires_at') or None
            allowed_ips = data.get('allowed_ips', '')
            
            api_key = generate_api_key()
            key_hash = hashlib.sha256(api_key.encode()).hexdigest()
            
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO api_keys (name, key_hash, owner_id, permissions, rate_limit, expires_at, allowed_ips)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (name, key_hash, session['user_id'], permissions, rate_limit, expires_at, allowed_ips))
            conn.commit()
            conn.close()
            
            return jsonify({'status': 'created', 'api_key': api_key})
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM api_keys WHERE owner_id = ? ORDER BY created_at DESC', (session['user_id'],))
    keys = cursor.fetchall()
    conn.close()
    
    return jsonify([dict(k) for k in keys])

@app.route('/api/keys/<int:key_id>/regenerate', methods=['POST'])
@require_auth
@require_role('owner')
def api_key_regenerate(key_id):
    try:
        api_key = generate_api_key()
        key_hash = hashlib.sha256(api_key.encode()).hexdigest()
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE api_keys SET key_hash = ?, requests_count = 0 WHERE id = ? AND owner_id = ?',
                      (key_hash, key_id, session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'regenerated', 'api_key': api_key})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/keys/<int:key_id>/revoke', methods=['POST'])
@require_auth
@require_role('owner')
def api_key_revoke(key_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE api_keys SET is_active = 0 WHERE id = ? AND owner_id = ?',
                      (key_id, session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'revoked'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/keys/<int:key_id>/activate', methods=['POST'])
@require_auth
@require_role('owner')
def api_key_activate(key_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE api_keys SET is_active = 1 WHERE id = ? AND owner_id = ?',
                      (key_id, session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'activated'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/keys/<int:key_id>/delete', methods=['POST'])
@require_auth
@require_role('owner')
def api_key_delete(key_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM api_keys WHERE id = ? AND owner_id = ?',
                      (key_id, session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/docs')
def api_docs():
    """API Documentation page"""
    base_url = get_setting('site_url', request.host_url.rstrip('/'))
    
    endpoints = [
        {'path': '/api/status', 'method': 'GET', 'auth': False, 'desc': 'Get system status'},
        {'path': '/api/servers', 'method': 'GET', 'auth': True, 'desc': 'List all servers'},
        {'path': '/api/servers', 'method': 'POST', 'auth': True, 'desc': 'Create new server'},
        {'path': '/api/server/<id>', 'method': 'GET', 'auth': True, 'desc': 'Get server details'},
        {'path': '/api/server/<id>/start', 'method': 'POST', 'auth': True, 'desc': 'Start server'},
        {'path': '/api/server/<id>/stop', 'method': 'POST', 'auth': True, 'desc': 'Stop server'},
        {'path': '/api/server/<id>/restart', 'method': 'POST', 'auth': True, 'desc': 'Restart server'},
        {'path': '/api/server/<id>/command', 'method': 'POST', 'auth': True, 'desc': 'Send console command'},
        {'path': '/api/server/<id>/files', 'method': 'GET', 'auth': True, 'desc': 'List files'},
        {'path': '/api/server/<id>/files/upload', 'method': 'POST', 'auth': True, 'desc': 'Upload files'},
        {'path': '/api/server/<id>/backups', 'method': 'GET', 'auth': True, 'desc': 'List backups'},
        {'path': '/api/server/<id>/backups', 'method': 'POST', 'auth': True, 'desc': 'Create backup'},
        {'path': '/api/server/<id>/stats', 'method': 'GET', 'auth': True, 'desc': 'Get server stats'},
        {'path': '/api/users', 'method': 'GET', 'auth': True, 'desc': 'List users (admin)'},
        {'path': '/api/users', 'method': 'POST', 'auth': True, 'desc': 'Create user (admin)'},
    ]
    
    return render_template('api_docs.html', endpoints=endpoints, base_url=base_url)

# endregion

# region ==================== TELEGRAM BOT ====================
@app.route('/settings/telegram', methods=['POST'])
@require_auth
@require_role('owner')
def telegram_settings_save():
    try:
        data = request.get_json() or request.form
        
        bot_token = data.get('bot_token', '')
        owner_chat_id = data.get('owner_chat_id', '')
        is_enabled = 1 if data.get('is_enabled') else 0
        notify_server_start = 1 if data.get('notify_server_start') else 0
        notify_server_stop = 1 if data.get('notify_server_stop') else 0
        notify_server_crash = 1 if data.get('notify_server_crash') else 0
        notify_user_login = 1 if data.get('notify_user_login') else 0
        notify_backup = 1 if data.get('notify_backup') else 0
        
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id FROM telegram_settings LIMIT 1')
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute('''
                UPDATE telegram_settings SET
                bot_token = ?, owner_chat_id = ?, is_enabled = ?,
                notify_server_start = ?, notify_server_stop = ?, notify_server_crash = ?,
                notify_user_login = ?, notify_backup = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (bot_token, owner_chat_id, is_enabled,
                  notify_server_start, notify_server_stop, notify_server_crash,
                  notify_user_login, notify_backup, existing['id']))
        else:
            cursor.execute('''
                INSERT INTO telegram_settings
                (bot_token, owner_chat_id, is_enabled,
                 notify_server_start, notify_server_stop, notify_server_crash,
                 notify_user_login, notify_backup)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (bot_token, owner_chat_id, is_enabled,
                  notify_server_start, notify_server_stop, notify_server_crash,
                  notify_user_login, notify_backup))
        
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'saved'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/telegram/test', methods=['POST'])
@require_auth
@require_role('owner')
def telegram_test():
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM telegram_settings WHERE is_enabled = 1 LIMIT 1')
        tg = cursor.fetchone()
        conn.close()
        
        if not tg or not tg['bot_token'] or not tg['owner_chat_id']:
            return jsonify({'error': 'Telegram not configured'}), 400
        
        # Simple test without actual HTTP request to avoid dependency
        return jsonify({'status': 'Configuration valid', 'note': 'Please install python-telegram-bot for full functionality'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== NOTIFICATIONS ====================
@app.route('/api/notifications')
@require_auth
def get_notifications():
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT * FROM notifications 
            WHERE user_id = ? 
            ORDER BY created_at DESC 
            LIMIT 50
        ''', (session['user_id'],))
        notifications = cursor.fetchall()
        conn.close()
        
        return jsonify([dict(n) for n in notifications])
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/<int:notif_id>/read', methods=['POST'])
@require_auth
def mark_notification_read(notif_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?',
                      (notif_id, session['user_id']))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'marked'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/notifications/read-all', methods=['POST'])
@require_auth
def mark_all_read():
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE notifications SET is_read = 1 WHERE user_id = ?',
                      (session['user_id'],))
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'marked_all'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== THEME & LANGUAGE ====================
@app.route('/api/theme/<theme_name>', methods=['POST'])
@require_auth
def set_theme(theme_name):
    if theme_name not in THEMES:
        return jsonify({'error': 'Invalid theme'}), 400
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET theme = ? WHERE id = ?', (theme_name, session['user_id']))
        conn.commit()
        conn.close()
        
        session['theme'] = theme_name
        return jsonify({'status': 'updated', 'theme': THEMES[theme_name]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/language/<lang>', methods=['POST'])
@require_auth
def set_language(lang):
    if lang not in TRANSLATIONS:
        return jsonify({'error': 'Invalid language'}), 400
    
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET language = ? WHERE id = ?', (lang, session['user_id']))
        conn.commit()
        conn.close()
        
        session['language'] = lang
        return jsonify({'status': 'updated'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== LOGS ====================
@app.route('/logs')
@require_auth
@require_role('owner', 'admin')
def logs_page():
    conn = db.get_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT al.*, u.username 
        FROM activity_logs al 
        LEFT JOIN users u ON al.user_id = u.id 
        ORDER BY al.created_at DESC 
        LIMIT 200
    ''')
    logs = cursor.fetchall()
    conn.close()
    
    return render_template('logs.html', logs=logs)

@app.route('/api/logs/clear', methods=['POST'])
@require_auth
@require_role('owner')
def clear_logs():
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM activity_logs')
        conn.commit()
        conn.close()
        
        return jsonify({'status': 'cleared'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# endregion

# region ==================== SERVER STATS API ====================
@app.route('/api/server/<int:server_id>/stats')
@require_auth
def server_stats(server_id):
    try:
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM servers WHERE id = ?', (server_id,))
        server = cursor.fetchone()
        conn.close()
        
        if not server:
            return jsonify({'error': 'Server not found'}), 404
        
        # Get server directory size
        sdir = get_server_dir(server_id)
        total_size = 0
        try:
            for dirpath, dirnames, filenames in os.walk(sdir):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    if os.path.exists(fp):
                        total_size += os.path.getsize(fp)
        except:
            pass
        
        uptime_seconds = 0
        if server['started_at'] and server['status'] == 'running':
            try:
                started = datetime.fromisoformat(server['started_at'])
                uptime_seconds = (datetime.now() - started).total_seconds()
            except:
                pass
        
        return jsonify({
            'id': server['id'],
            'name': server['name'],
            'status': server['status'],
            'runtime': server['runtime'],
            'ram': server['ram'],
            'cpu': server['cpu'],
            'disk': server['disk'],
            'disk_used': total_size,
            'port': server['port'],
            'uptime': uptime_seconds,
            'uptime_formatted': format_uptime(uptime_seconds),
            'crash_count': server['crash_count'],
            'started_at': server['started_at'],
            'created_at': server['created_at']
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/stats')
@require_auth
def dashboard_stats():
    """Real-time dashboard stats"""
    sys_stats = get_system_stats()
    db_stats = get_db_stats()
    
    return jsonify({
        'system': sys_stats,
        'database': db_stats,
        'timestamp': datetime.now().isoformat()
    })

# endregion

# region ==================== SOCKET.IO EVENTS ====================
@socketio.on('connect')
def handle_connect():
    emit('connected', {'status': 'connected', 'time': datetime.now().isoformat()})

@socketio.on('disconnect')
def handle_disconnect():
    pass

@socketio.on('join_server')
def handle_join_server(data):
    server_id = data.get('server_id')
    if server_id:
        room = f'server_{server_id}'
        join_room(room)
        
        # Send current status
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT status FROM servers WHERE id = ?', (server_id,))
        server = cursor.fetchone()
        conn.close()
        
        if server:
            emit('status_change', {
                'server_id': server_id,
                'status': server['status']
            })

@socketio.on('leave_server')
def handle_leave_server(data):
    server_id = data.get('server_id')
    if server_id:
        leave_room(f'server_{server_id}')

@socketio.on('console_command')
def handle_console_command(data):
    server_id = data.get('server_id')
    command = data.get('command', '')
    
    if not server_id or not command:
        return
    
    try:
        if server_id in server_processes:
            proc = server_processes[server_id]
            proc.stdin.write(command + '\n')
            proc.stdin.flush()
        
        # Broadcast to room
        emit('console_output', {
            'server_id': server_id,
            'line': f">>> {command}"
        }, room=f'server_{server_id}', broadcast=True)
        
    except Exception as e:
        emit('console_error', {'error': str(e)})

@socketio.on('request_stats')
def handle_request_stats():
    """Send real-time stats to client"""
    try:
        sys_stats = get_system_stats()
        db_stats = get_db_stats()
        
        emit('stats_update', {
            'system': sys_stats,
            'database': db_stats,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        emit('stats_error', {'error': str(e)})

# endregion

# region ==================== BACKGROUND TASKS ====================
def schedule_background_tasks():
    """Background task scheduler"""
    def run_schedules():
        while True:
            try:
                time.sleep(60)  # Check every minute
                
                conn = db.get_connection()
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM schedules 
                    WHERE is_enabled = 1 
                    AND (next_run IS NULL OR next_run <= CURRENT_TIMESTAMP)
                ''')
                schedules = cursor.fetchall()
                
                for sch in schedules:
                    server_id = sch['server_id']
                    action = sch['action']
                    payload = sch['payload']
                    
                    if action == 'start':
                        with app.test_client() as client:
                            client.post(f'/api/server/{server_id}/start')
                    elif action == 'stop':
                        with app.test_client() as client:
                            client.post(f'/api/server/{server_id}/stop')
                    elif action == 'restart':
                        with app.test_client() as client:
                            client.post(f'/api/server/{server_id}/restart')
                    elif action == 'backup':
                        with app.test_client() as client:
                            client.post(f'/api/server/{server_id}/backups',
                                       json={'is_auto': 1})
                    elif action == 'command' and payload:
                        if server_id in server_processes:
                            proc = server_processes[server_id]
                            try:
                                proc.stdin.write(payload + '\n')
                                proc.stdin.flush()
                            except:
                                pass
                    
                    # Update schedule
                    cursor.execute('''
                        UPDATE schedules 
                        SET last_run = CURRENT_TIMESTAMP, 
                            next_run = datetime(CURRENT_TIMESTAMP, '+1 hour'),
                            run_count = run_count + 1
                        WHERE id = ?
                    ''', (sch['id'],))
                
                conn.commit()
                conn.close()
                
            except Exception as e:
                logging.error(f"Schedule runner error: {e}")
    
    thread = threading.Thread(target=run_schedules, daemon=True)
    thread.start()

# endregion

# region ==================== AUTO-DETECT & STARTUP ====================
def get_local_ip():
    """Get local IP address"""
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def print_banner():
    port = int(os.environ.get("PORT", "10005"))
    local_ip = get_local_ip()
    
    banner = f"""
{'='*50}
    NESTPANEL - Server Hosting Platform
    
    Platform Started Successfully
    
    Host        : 0.0.0.0
    Port        : {port}
    Local URL   : http://127.0.0.1:{port}
    LAN URL     : http://{local_ip}:{port}
    
    Runtime     : Flask + Socket.IO
    Database    : SQLite
    
    Platform Version : 1.0.0
    
{'='*50}
"""
    print(banner)
    logging.info(f"NestPanel started on port {port}")

# endregion

# region ==================== MAIN ====================
if __name__ == '__main__':
    # Initialize database
    db.init_db()
    
    # Print startup banner
    print_banner()
    
    # Start background tasks
    schedule_background_tasks()
    
    # Run with Eventlet production server
    import eventlet
    eventlet.monkey_patch()
    
    PORT = int(os.environ.get("PORT", 10005))
    socketio.run(app, host="0.0.0.0", port=PORT, 
                 debug=False, use_reloader=False)