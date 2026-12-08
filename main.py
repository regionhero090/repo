"""Peyk - Purple Messenger (single file, ready to run)"""
from flask import Flask, render_template_string, request, redirect, url_for, jsonify
from flask_socketio import SocketIO, emit, join_room
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os, random

app = Flask(__name__)
app.config['SECRET_KEY'] = 'peyk-secret-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///peyk.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
socketio = SocketIO(app, cors_allowed_origins="*")
login_manager = LoginManager(app)
login_manager.login_view = 'login'

T = {
    'fa': {
        'app_name': 'پیک', 'tagline': 'پیام‌رسان بنفش',
        'login': 'ورود', 'register': 'ثبت‌نام',
        'username': 'نام کاربری', 'password': 'رمز عبور',
        'full_name': 'نام کامل', 'bio': 'بیوگرافی',
        'no_account': 'حساب ندارید؟', 'have_account': 'حساب دارید؟',
        'chats': 'چت‌ها', 'settings': 'تنظیمات',
        'new_chat': 'چت جدید', 'new_group': 'گروه جدید',
        'type_message': 'پیام بنویسید...',
        'online': 'آنلاین', 'offline': 'آفلاین', 'typing': 'در حال تایپ...',
        'delete_for_me': 'حذف برای من', 'delete_for_all': 'حذف برای همه',
        'logout': 'خروج', 'change_password': 'تغییر رمز',
        'language': 'زبان', 'theme': 'تم',
        'save': 'ذخیره', 'group_name': 'نام گروه',
        'members': 'اعضا', 'add_member': 'افزودن عضو', 'create': 'ایجاد',
        'empty_chats': 'هنوز چتی ندارید. با دکمه + یک چت جدید بسازید!',
        'search_users': 'جستجوی کاربران...', 'profile': 'پروفایل',
        'current_password': 'رمز فعلی', 'new_password': 'رمز جدید',
        'select_chat': 'یک چت را انتخاب کنید',
        'no_messages': 'هنوز پیامی نیست. سلام کنید! 👋',
        'error_user_exists': 'این نام کاربری قبلاً وجود دارد',
        'error_invalid': 'نام کاربری یا رمز نادرست است',
        'error_empty': 'همه فیلدها را پر کنید',
        'error_password': 'رمز فعلی نادرست است',
        'search_placeholder': 'جستجو...', 'password_changed': 'رمز تغییر کرد',
    },
    'en': {
        'app_name': 'Peyk', 'tagline': 'Purple Messenger',
        'login': 'Login', 'register': 'Register',
        'username': 'Username', 'password': 'Password',
        'full_name': 'Full Name', 'bio': 'Bio',
        'no_account': "Don't have an account?", 'have_account': 'Have an account?',
        'chats': 'Chats', 'settings': 'Settings',
        'new_chat': 'New Chat', 'new_group': 'New Group',
        'type_message': 'Type a message...',
        'online': 'online', 'offline': 'offline', 'typing': 'typing...',
        'delete_for_me': 'Delete for me', 'delete_for_all': 'Delete for everyone',
        'logout': 'Logout', 'change_password': 'Change Password',
        'language': 'Language', 'theme': 'Theme',
        'save': 'Save', 'group_name': 'Group Name',
        'members': 'Members', 'add_member': 'Add Member', 'create': 'Create',
        'empty_chats': 'No chats yet. Tap + to start one!',
        'search_users': 'Search users...', 'profile': 'Profile',
        'current_password': 'Current Password', 'new_password': 'New Password',
        'select_chat': 'Select a chat',
        'no_messages': 'No messages yet. Say hi! 👋',
        'error_user_exists': 'Username already exists',
        'error_invalid': 'Invalid username or password',
        'error_empty': 'Please fill all fields',
        'error_password': 'Current password is incorrect',
        'search_placeholder': 'Search...', 'password_changed': 'Password changed',
    }
}

chat_members = db.Table('chat_members',
    db.Column('user_id', db.Integer, db.ForeignKey('user.id')),
    db.Column('chat_id', db.Integer, db.ForeignKey('chat.id'))
)

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(120))
    bio = db.Column(db.String(255), default='')
    avatar_color = db.Column(db.String(20), default='#8B5CF6')
    language = db.Column(db.String(5), default='fa')
    theme = db.Column(db.String(10), default='light')
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    def set_password(self, p): self.password_hash = generate_password_hash(p)
    def check_password(self, p): return check_password_hash(self.password_hash, p)

class Chat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120))
    is_group = db.Column(db.Boolean, default=False)
    members = db.relationship('User', secondary=chat_members, backref='chats')

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    chat_id = db.Column(db.Integer, db.ForeignKey('chat.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_read = db.Column(db.Boolean, default=False)
    deleted_for_all = db.Column(db.Boolean, default=False)
    hidden_for = db.Column(db.Text, default='')
    sender = db.relationship('User', foreign_keys=[sender_id])

@login_manager.user_loader
def load_user(uid): return User.query.get(int(uid))

COLORS = ['#8B5CF6','#7C3AED','#A78BFA','#9333EA','#7E22CE','#C084FC','#A855F7','#6D28D9']
def pick_color(): return random.choice(COLORS)

def chat_name(chat, me):
    if chat.is_group: return chat.name
    o = next((m for m in chat.members if m.id != me.id), None)
    return (o.full_name or o.username) if o else 'Unknown'

def chat_other(chat, me):
    if chat.is_group: return None
    return next((m for m in chat.members if m.id != me.id), None)

online_users = {}

@socketio.on('connect')
def on_connect():
    if current_user.is_authenticated:
        online_users.setdefault(current_user.id, set()).add(request.sid)
        for c in current_user.chats: join_room(f'chat_{c.id}')
        emit('presence', {'user_id': current_user.id, 'online': True}, broadcast=True)

@socketio.on('disconnect')
def on_disconnect():
    if current_user.is_authenticated:
        s = online_users.get(current_user.id, set()); s.discard(request.sid)
        if not s:
            current_user.last_seen = datetime.utcnow(); db.session.commit()
            emit('presence', {'user_id': current_user.id, 'online': False}, broadcast=True)

@socketio.on('send_message')
def on_send(data):
    if not current_user.is_authenticated: return
    chat = Chat.query.get(data.get('chat_id'))
    if not chat or current_user not in chat.members: return
    txt = (data.get('text') or '').strip()
    if not txt: return
    m = Message(chat_id=chat.id, sender_id=current_user.id, text=txt)
    db.session.add(m); db.session.commit()
    emit('new_message', {
        'id': m.id, 'chat_id': chat.id, 'sender_id': current_user.id,
        'sender_name': current_user.full_name or current_user.username,
        'text': m.text, 'time': m.created_at.strftime('%H:%M'), 'is_read': False,
    }, room=f'chat_{chat.id}')

@socketio.on('typing')
def on_typing(data):
    if not current_user.is_authenticated: return
    emit('user_typing', {'chat_id': data.get('chat_id'), 'user_id': current_user.id},
         room=f'chat_{data.get("chat_id")}', include_self=False)

@socketio.on('mark_read')
def on_read(data):
    if not current_user.is_authenticated: return
    cid = data.get('chat_id')
    chat = Chat.query.get(cid)
    if not chat or current_user not in chat.members: return
    for m in Message.query.filter_by(chat_id=cid, is_read=False).filter(Message.sender_id != current_user.id).all():
        m.is_read = True
    db.session.commit()
    emit('messages_read', {'chat_id': cid}, room=f'chat_{cid}')

@app.route('/')
@login_required
def index():
    lang = current_user.language or 'fa'
    return render_template_string(MAIN_HTML, t=T[lang], lang=lang, user=current_user)

@app.route('/login', methods=['GET','POST'])
def login():
    lang = request.args.get('lang','fa'); t = T[lang]; error = None
    if request.method == 'POST':
        u = User.query.filter_by(username=request.form.get('username','').strip()).first()
        if u and u.check_password(request.form.get('password','')):
            login_user(u); return redirect(url_for('index'))
        error = t['error_invalid']
    return render_template_string(AUTH_HTML, t=t, lang=lang, mode='login', error=error)

@app.route('/register', methods=['GET','POST'])
def register():
    lang = request.args.get('lang','fa'); t = T[lang]; error = None
    if request.method == 'POST':
        un = request.form.get('username','').strip()
        pw = request.form.get('password','')
        fn = request.form.get('full_name','').strip() or un
        bio = request.form.get('bio','').strip()
        if not un or not pw: error = t['error_empty']
        elif User.query.filter_by(username=un).first(): error = t['error_user_exists']
        else:
            u = User(username=un, full_name=fn, bio=bio, avatar_color=pick_color(), language=lang)
            u.set_password(pw); db.session.add(u); db.session.commit()
            login_user(u); return redirect(url_for('index'))
    return render_template_string(AUTH_HTML, t=t, lang=lang, mode='register', error=error)

@app.route('/logout')
@login_required
def logout():
    logout_user(); return redirect(url_for('login'))

@app.route('/api/me')
@login_required
def api_me():
    return jsonify({'id': current_user.id, 'username': current_user.username,
        'full_name': current_user.full_name, 'bio': current_user.bio,
        'avatar_color': current_user.avatar_color, 'language': current_user.language,
        'theme': current_user.theme})

@app.route('/api/chats')
@login_required
def api_chats():
    out = []
    for c in current_user.chats:
        last = Message.query.filter_by(chat_id=c.id, deleted_for_all=False).order_by(Message.created_at.desc()).first()
        o = chat_other(c, current_user)
        prev = last.text[:40] if last and str(current_user.id) not in (last.hidden_for or '').split(',') else ''
        tm = last.created_at.strftime('%H:%M') if last else ''
        out.append({'id': c.id, 'name': chat_name(c, current_user), 'is_group': c.is_group,
            'color': o.avatar_color if o else '#8B5CF6', 'preview': prev, 'time': tm,
            'online': (o.id in online_users) if o else False,
            'other_id': o.id if o else None,
            'member_count': len(c.members) if c.is_group else 0})
    out.sort(key=lambda x: x['time'], reverse=True)
    return jsonify(out)

@app.route('/api/messages/<int:cid>')
@login_required
def api_msgs(cid):
    chat = Chat.query.get_or_404(cid)
    if current_user not in chat.members: return jsonify({'error':'forbidden'}), 403
    msgs = Message.query.filter_by(chat_id=cid).order_by(Message.created_at.asc()).all()
    out = []
    for m in msgs:
        if m.deleted_for_all:
            out.append({'id': m.id, 'sender_id': m.sender_id, 'deleted': True}); continue
        if str(current_user.id) in (m.hidden_for or '').split(','): continue
        out.append({'id': m.id, 'sender_id': m.sender_id,
            'sender_name': m.sender.full_name or m.sender.username,
            'text': m.text, 'time': m.created_at.strftime('%H:%M'),
            'date': m.created_at.strftime('%Y-%m-%d'),
            'is_read': m.is_read, 'deleted': False})
    for m in msgs:
        if not m.is_read and m.sender_id != current_user.id: m.is_read = True
    db.session.commit()
    o = chat_other(chat, current_user)
    info = {'id': chat.id, 'name': chat_name(chat, current_user), 'is_group': chat.is_group,
        'color': o.avatar_color if o else '#8B5CF6',
        'online': (o.id in online_users) if o else False,
        'other_id': o.id if o else None, 'member_count': len(chat.members),
        'members': [{'id': x.id, 'name': x.full_name or x.username, 'color': x.avatar_color} for x in chat.members] if chat.is_group else []}
    return jsonify({'messages': out, 'chat': info})

@app.route('/api/search_users')
@login_required
def api_search():
    q = request.args.get('q','').strip()
    if not q: return jsonify([])
    us = User.query.filter((User.username.ilike(f'%{q}%')) | (User.full_name.ilike(f'%{q}%'))).filter(User.id != current_user.id).limit(20).all()
    return jsonify([{'id': u.id, 'name': u.full_name or u.username, 'username': u.username, 'color': u.avatar_color} for u in us])

@app.route('/api/start_chat/<int:uid>', methods=['POST'])
@login_required
def api_start(uid):
    o = User.query.get_or_404(uid)
    for c in current_user.chats:
        if not c.is_group and o in c.members and len(c.members) == 2:
            return jsonify({'chat_id': c.id})
    c = Chat(is_group=False, name='')
    c.members.append(current_user); c.members.append(o)
    db.session.add(c); db.session.commit()
    join_room(f'chat_{c.id}')
    return jsonify({'chat_id': c.id})

@app.route('/api/create_group', methods=['POST'])
@login_required
def api_cgroup():
    d = request.get_json(); name = (d.get('name') or '').strip(); ids = d.get('members', [])
    if not name or not ids: return jsonify({'error':'invalid'}), 400
    c = Chat(name=name, is_group=True); c.members.append(current_user)
    for i in ids:
        u = User.query.get(i)
        if u and u not in c.members: c.members.append(u)
    db.session.add(c); db.session.commit()
    join_room(f'chat_{c.id}')
    return jsonify({'chat_id': c.id})

@app.route('/api/add_member/<int:cid>', methods=['POST'])
@login_required
def api_addm(cid):
    c = Chat.query.get_or_404(cid)
    if not c.is_group or current_user not in c.members: return jsonify({'error':'forbidden'}), 403
    u = User.query.get(request.get_json().get('user_id'))
    if u and u not in c.members:
        c.members.append(u); db.session.commit()
    return jsonify({'ok': True})

@app.route('/api/delete_message/<int:mid>', methods=['POST'])
@login_required
def api_del(mid):
    m = Message.query.get_or_404(mid); mode = request.get_json().get('mode','me')
    if mode == 'all' and m.sender_id == current_user.id: m.deleted_for_all = True
    else:
        h = [x for x in (m.hidden_for or '').split(',') if x]; h.append(str(current_user.id))
        m.hidden_for = ','.join(h)
    db.session.commit()
    socketio.emit('message_deleted', {'msg_id': mid, 'chat_id': m.chat_id, 'mode': mode}, room=f'chat_{m.chat_id}')
    return jsonify({'ok': True})

@app.route('/api/update_profile', methods=['POST'])
@login_required
def api_up():
    d = request.get_json()
    for k in ['full_name','bio','avatar_color','language','theme']:
        if k in d: setattr(current_user, k, d[k])
    db.session.commit(); return jsonify({'ok': True})

@app.route('/api/change_password', methods=['POST'])
@login_required
def api_cp():
    d = request.get_json()
    if not current_user.check_password(d.get('current','')): return jsonify({'error':'password'}), 400
    current_user.set_password(d.get('new','')); db.session.commit()
    return jsonify({'ok': True})
  
# ============================================================
# HTML TEMPLATES (self-contained, no BASE_HEAD dependency)
# ============================================================

SHARED_CSS = """
:root {
  --purple: #8B5CF6; --purple-dark: #7C3AED; --purple-light: #A78BFA;
  --purple-bg: #F5F3FF; --purple-bg-dark: #1A1625;
  --bg: #F5F3FF; --bg-2: #ffffff; --text: #1f1b2e; --text-2: #6b7280;
  --border: #e9e5f5; --bubble-theirs: #ffffff; --bubble-theirs-text: #1f1b2e;
  --header-bg: rgba(255,255,255,0.85);
}
[data-theme="dark"] {
  --bg: #1A1625; --bg-2: #241d36; --text: #f0eaff; --text-2: #a89ec5;
  --border: #2f2745; --bubble-theirs: #2a2240; --bubble-theirs-text: #f0eaff;
  --header-bg: rgba(26,22,37,0.85);
}
* { margin: 0; padding: 0; box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
html, body { height: 100%; overflow: hidden; }
body { font-family: 'Vazirmatn', sans-serif; background: var(--bg); color: var(--text);
  transition: background 0.3s, color 0.3s; }
button { font-family: inherit; cursor: pointer; border: none; background: none; color: inherit; }
input, textarea { font-family: inherit; }
.avatar { border-radius: 50%; display: flex; align-items: center; justify-content: center;
  color: white; font-weight: 700; flex-shrink: 0;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA); user-select: none; }
input::placeholder, textarea::placeholder { color: var(--text-2); }
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-thumb { background: rgba(139,92,246,0.25); border-radius: 3px; }
"""

HTML_HEAD = """<!DOCTYPE html>
<html lang="{{ lang }}" dir="{{ 'rtl' if lang == 'fa' else 'ltr' }}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>{{ t.app_name }}</title>
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.1/css/all.min.css">
<style>""" + SHARED_CSS + """</style>
</head>
<body>
"""

# ---------- AUTH PAGE ----------
AUTH_HTML = HTML_HEAD + """
<style>
.auth-wrap { min-height: 100vh; display: flex; align-items: center; justify-content: center;
  padding: 20px; background: radial-gradient(circle at 20% 20%, rgba(139,92,246,0.15), transparent 50%),
  radial-gradient(circle at 80% 80%, rgba(167,139,250,0.15), transparent 50%); }
.auth-card { width: 100%; max-width: 420px; background: var(--bg-2); border-radius: 32px;
  padding: 40px 32px; box-shadow: 0 20px 60px rgba(139,92,246,0.2);
  border: 1px solid var(--border); animation: slideUp 0.5s ease; }
@keyframes slideUp { from { opacity:0; transform: translateY(20px); } to { opacity:1; transform: translateY(0); } }
.logo-badge { width: 80px; height: 80px; border-radius: 24px;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA);
  display: flex; align-items: center; justify-content: center;
  font-size: 36px; color: white; margin: 0 auto 20px;
  box-shadow: 0 10px 30px rgba(139,92,246,0.4); }
.auth-title { text-align: center; font-size: 26px; font-weight: 700; margin-bottom: 6px; }
.auth-sub { text-align: center; color: var(--text-2); font-size: 14px; margin-bottom: 28px; }
.form-group { margin-bottom: 16px; }
.form-label { display: block; font-size: 13px; font-weight: 500; margin-bottom: 8px; color: var(--text-2); }
.input-box { width: 100%; border-radius: 24px; padding: 14px 20px;
  border: 2px solid var(--border); background: var(--bg); color: var(--text);
  font-size: 15px; outline: none; transition: all 0.2s; }
.input-box:focus { border-color: #8B5CF6; box-shadow: 0 0 0 4px rgba(139,92,246,0.1); }
.btn-primary { width: 100%; padding: 14px; border-radius: 24px;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA); color: white;
  font-weight: 600; font-size: 16px; margin-top: 8px;
  box-shadow: 0 6px 20px rgba(139,92,246,0.4); transition: transform 0.15s; }
.btn-primary:active { transform: scale(0.98); }
.auth-switch { text-align: center; margin-top: 20px; font-size: 14px; color: var(--text-2); }
.auth-switch a { color: #8B5CF6; font-weight: 600; text-decoration: none; }
.error-msg { background: #fee2e2; color: #b91c1c; padding: 10px 16px;
  border-radius: 14px; font-size: 13px; margin-bottom: 16px; text-align: center; }
.lang-switch { display: flex; justify-content: center; gap: 8px; margin-top: 16px; }
.lang-switch a { padding: 6px 14px; border-radius: 20px; font-size: 13px;
  background: var(--bg); color: var(--text-2); text-decoration: none;
  border: 1px solid var(--border); }
.lang-switch a.active { background: #8B5CF6; color: white; border-color: #8B5CF6; }
</style>
<div class="auth-wrap">
  <div class="auth-card">
    <div class="logo-badge"><i class="fa-solid fa-comment-dots"></i></div>
    <div class="auth-title">{{ t.app_name }}</div>
    <div class="auth-sub">{{ t.tagline }}</div>
    {% if error %}<div class="error-msg">{{ error }}</div>{% endif %}
    <form method="POST">
      {% if mode == 'register' %}
      <div class="form-group">
        <label class="form-label">{{ t.full_name }}</label>
        <input class="input-box" name="full_name" placeholder="{{ t.full_name }}">
      </div>
      {% endif %}
      <div class="form-group">
        <label class="form-label">{{ t.username }}</label>
        <input class="input-box" name="username" required autocomplete="username">
      </div>
      <div class="form-group">
        <label class="form-label">{{ t.password }}</label>
        <input class="input-box" type="password" name="password" required>
      </div>
      {% if mode == 'register' %}
      <div class="form-group">
        <label class="form-label">{{ t.bio }}</label>
        <input class="input-box" name="bio" placeholder="{{ t.bio }}">
      </div>
      {% endif %}
      <button type="submit" class="btn-primary">{{ t.register if mode == 'register' else t.login }}</button>
    </form>
    <div class="auth-switch">
      {% if mode == 'login' %}
        {{ t.no_account }} <a href="{{ url_for('register', lang=lang) }}">{{ t.register }}</a>
      {% else %}
        {{ t.have_account }} <a href="{{ url_for('login', lang=lang) }}">{{ t.login }}</a>
      {% endif %}
    </div>
    <div class="lang-switch">
      <a href="?lang=fa" class="{{ 'active' if lang=='fa' else '' }}">فارسی</a>
      <a href="?lang=en" class="{{ 'active' if lang=='en' else '' }}">English</a>
    </div>
  </div>
</div>
</body>
</html>
"""

# ---------- MAIN PAGE ----------
MAIN_HTML = HTML_HEAD + """
<style>
.app { display: flex; height: 100vh; height: 100dvh; overflow: hidden; }
.sidebar { width: 100%; max-width: 420px; background: var(--bg); display: flex;
  flex-direction: column; border-right: 1px solid var(--border);
  transition: transform 0.3s ease; position: relative; z-index: 5; }
.sidebar-header { padding: 14px 16px; background: var(--header-bg);
  backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
  border-bottom: 1px solid var(--border); display: flex; align-items: center; gap: 10px; }
.sidebar-logo { width: 40px; height: 40px; border-radius: 14px;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA);
  display: flex; align-items: center; justify-content: center;
  color: white; font-size: 18px; box-shadow: 0 4px 12px rgba(139,92,246,0.4); }
.sidebar-title { font-weight: 700; font-size: 18px; flex: 1; }
.icon-btn { width: 40px; height: 40px; border-radius: 50%; display: flex;
  align-items: center; justify-content: center; color: var(--text-2);
  font-size: 17px; transition: background 0.2s, color 0.2s; }
.icon-btn:hover, .icon-btn:active { background: rgba(139,92,246,0.12); color: #8B5CF6; }
.search-bar { padding: 10px 16px 4px; }
.search-wrap { position: relative; }
.search-input { width: 100%; border-radius: 20px; padding: 10px 18px 10px 44px;
  border: none; background: var(--bg-2); color: var(--text); font-size: 14px;
  outline: none; transition: box-shadow 0.2s; }
.search-input:focus { box-shadow: 0 0 0 3px rgba(139,92,246,0.2); }
.search-wrap i { position: absolute; top: 50%; transform: translateY(-50%);
  left: 16px; color: var(--text-2); font-size: 13px; pointer-events: none; }
[dir="rtl"] .search-input { padding: 10px 44px 10px 18px; }
[dir="rtl"] .search-wrap i { left: auto; right: 16px; }
.chat-list { flex: 1; overflow-y: auto; padding: 6px 8px 90px; }
.chat-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px;
  border-radius: 20px; cursor: pointer; transition: background 0.15s; position: relative; }
.chat-item:hover { background: rgba(139,92,246,0.08); }
.chat-item.active { background: rgba(139,92,246,0.15); }
.chat-item .avatar { width: 52px; height: 52px; font-size: 20px; }
.chat-item .chat-info { flex: 1; min-width: 0; }
.chat-item .chat-name { font-weight: 600; font-size: 15px; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.chat-item .chat-preview { font-size: 13px; color: var(--text-2);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-top: 2px; }
.chat-item .chat-meta { display: flex; flex-direction: column;
  align-items: flex-end; gap: 4px; flex-shrink: 0; }
.chat-item .chat-time { font-size: 11px; color: var(--text-2); }
.online-dot { width: 12px; height: 12px; border-radius: 50%; background: #22c55e;
  border: 2px solid var(--bg); position: absolute; bottom: 8px; left: 56px; }
[dir="ltr"] .online-dot { left: auto; right: 56px; }
.fab { position: absolute; bottom: 20px; right: 20px; width: 56px; height: 56px;
  border-radius: 50%; background: linear-gradient(135deg, #8B5CF6, #A78BFA);
  color: white; font-size: 22px; display: flex; align-items: center;
  justify-content: center; box-shadow: 0 4px 16px rgba(139,92,246,0.5);
  transition: transform 0.2s; z-index: 10; }
[dir="rtl"] .fab { right: auto; left: 20px; }
.fab:active { transform: scale(0.92); }
.chat-panel { flex: 1; display: flex; flex-direction: column;
  background: var(--bg); position: relative; min-width: 0; }
.empty-state { flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center; color: var(--text-2);
  gap: 16px; padding: 40px; text-align: center; }
.empty-state .logo-badge-big { width: 100px; height: 100px; border-radius: 30px;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA);
  display: flex; align-items: center; justify-content: center;
  color: white; font-size: 44px; box-shadow: 0 10px 30px rgba(139,92,246,0.35); }
.chat-header { display: flex; align-items: center; gap: 12px; padding: 12px 16px;
  background: var(--header-bg); backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px); border-bottom: 1px solid var(--border); }
.back-btn { display: none; }
.chat-header .avatar { width: 44px; height: 44px; font-size: 18px; }
.chat-header-info { flex: 1; min-width: 0; }
.chat-header-name { font-weight: 700; font-size: 16px; overflow: hidden;
  text-overflow: ellipsis; white-space: nowrap; }
.chat-header-status { font-size: 12px; color: var(--text-2); margin-top: 2px; }
.chat-header-status.typing { color: #8B5CF6; font-weight: 500; }
.messages { flex: 1; overflow-y: auto; padding: 16px 16px 8px;
  display: flex; flex-direction: column; gap: 4px; scroll-behavior: smooth; }
.day-divider { text-align: center; font-size: 11px; color: var(--text-2);
  padding: 12px 0 8px; font-weight: 500; }
.msg-row { display: flex; margin-bottom: 2px; animation: msgIn 0.25s ease; }
@keyframes msgIn { from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); } }
.msg-row.mine { justify-content: flex-end; }
.message-bubble { max-width: 75%; padding: 8px 14px; border-radius: 18px;
  font-size: 14px; line-height: 1.45; position: relative;
  word-wrap: break-word; box-shadow: 0 1px 2px rgba(0,0,0,0.04); }
.message-bubble.mine { background: linear-gradient(135deg, #8B5CF6, #A78BFA);
  color: white; border-bottom-right-radius: 4px; }
[dir="rtl"] .message-bubble.mine { border-bottom-right-radius: 18px;
  border-bottom-left-radius: 4px; }
.message-bubble.theirs { background: var(--bubble-theirs);
  color: var(--bubble-theirs-text); border-bottom-left-radius: 4px; }
[dir="rtl"] .message-bubble.theirs { border-bottom-left-radius: 18px;
  border-bottom-right-radius: 4px; }
.sender-name { font-size: 11px; font-weight: 700; color: #8B5CF6; margin-bottom: 2px; }
.msg-meta { font-size: 10px; margin-top: 2px; display: flex;
  align-items: center; gap: 4px; justify-content: flex-end; opacity: 0.85; }
.message-bubble.mine .msg-meta { color: rgba(255,255,255,0.9); }
.message-bubble.theirs .msg-meta { color: var(--text-2); }
.msg-meta .ticks { color: #A78BFA; font-size: 11px; }
.message-bubble.mine .msg-meta .ticks { color: rgba(255,255,255,0.95); }
.message-bubble.mine .msg-meta .ticks.read { color: #E9D5FF; }
.deleted-msg { font-style: italic; opacity: 0.6; font-size: 13px; }
.input-bar { padding: 10px 12px calc(10px + env(safe-area-inset-bottom, 0px));
  background: var(--header-bg); backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px); border-top: 1px solid var(--border);
  display: flex; align-items: flex-end; gap: 8px; }
.input-box { flex: 1; min-height: 44px; max-height: 120px; border-radius: 24px;
  padding: 12px 18px; border: 2px solid transparent; background: var(--bg-2);
  color: var(--text); font-size: 14px; outline: none; resize: none;
  transition: border-color 0.2s; font-family: inherit; line-height: 1.4; }
.input-box:focus { border-color: #8B5CF6; }
.send-btn { width: 48px; height: 48px; border-radius: 50%;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA); color: white;
  font-size: 18px; display: flex; align-items: center; justify-content: center;
  box-shadow: 0 4px 12px rgba(139,92,246,0.4); transition: transform 0.15s;
  flex-shrink: 0; }
.send-btn:active { transform: scale(0.9); }
.modal-overlay { position: fixed; inset: 0; z-index: 100; background: rgba(20,15,35,0.5);
  backdrop-filter: blur(4px); display: none; align-items: flex-end;
  justify-content: center; }
.modal-overlay.active { display: flex; animation: fadeIn 0.2s; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.modal { width: 100%; max-width: 500px; background: var(--bg-2);
  border-radius: 28px 28px 0 0; padding: 24px 20px calc(24px + env(safe-area-inset-bottom, 0px));
  max-height: 85vh; overflow-y: auto; animation: slideUpModal 0.3s ease; }
@keyframes slideUpModal { from { transform: translateY(100%); }
  to { transform: translateY(0); } }
.modal-title { font-size: 18px; font-weight: 700; margin-bottom: 20px;
  display: flex; align-items: center; justify-content: space-between; }
.modal-close { color: var(--text-2); font-size: 20px; }
.form-group { margin-bottom: 14px; }
.form-label { display: block; font-size: 13px; font-weight: 500;
  margin-bottom: 8px; color: var(--text-2); }
.form-input { width: 100%; border-radius: 16px; padding: 12px 18px;
  border: 2px solid var(--border); background: var(--bg); color: var(--text);
  font-size: 14px; outline: none; transition: border-color 0.2s;
  font-family: inherit; }
.form-input:focus { border-color: #8B5CF6; }
.btn-primary { width: 100%; padding: 13px; border-radius: 18px;
  background: linear-gradient(135deg, #8B5CF6, #A78BFA); color: white;
  font-weight: 600; font-size: 15px; box-shadow: 0 6px 20px rgba(139,92,246,0.35);
  transition: transform 0.15s; }
.btn-primary:active { transform: scale(0.98); }
.btn-secondary { width: 100%; padding: 12px; border-radius: 18px;
  background: var(--bg); color: var(--text); font-weight: 500; font-size: 14px;
  border: 1px solid var(--border); margin-top: 8px; }
.user-result { display: flex; align-items: center; gap: 12px; padding: 10px;
  border-radius: 16px; cursor: pointer; transition: background 0.15s; }
.user-result:hover { background: rgba(139,92,246,0.08); }
.user-result .avatar { width: 44px; height: 44px; font-size: 16px; }
.user-result .name { font-weight: 600; font-size: 14px; }
.user-result .username { font-size: 12px; color: var(--text-2); }
.profile-header { display: flex; flex-direction: column; align-items: center;
  gap: 10px; padding: 8px 0 20px; }
.profile-header .avatar { width: 90px; height: 90px; font-size: 34px;
  box-shadow: 0 8px 24px rgba(139,92,246,0.35); }
.color-picker { display: flex; gap: 8px; flex-wrap: wrap;
  justify-content: center; margin-top: 8px; }
.color-dot { width: 32px; height: 32px; border-radius: 50%; cursor: pointer;
  border: 3px solid transparent; transition: transform 0.15s, border-color 0.15s; }
.color-dot:hover { transform: scale(1.1); }
.color-dot.selected { border-color: var(--text); }
.toggle-row { display: flex; align-items: center; justify-content: space-between;
  padding: 14px 0; border-bottom: 1px solid var(--border); }
.toggle-row:last-child { border-bottom: none; }
.toggle-label { font-size: 14px; font-weight: 500; display: flex;
  align-items: center; gap: 10px; }
.toggle-label i { color: #8B5CF6; width: 20px; text-align: center; }
.switch { width: 48px; height: 28px; border-radius: 14px; background: var(--border);
  position: relative; transition: background 0.2s; cursor: pointer; }
.switch.on { background: #8B5CF6; }
.switch::after { content: ''; position: absolute; width: 22px; height: 22px;
  border-radius: 50%; background: white; top: 3px; left: 3px;
  transition: transform 0.2s; box-shadow: 0 2px 4px rgba(0,0,0,0.2); }
.switch.on::after { transform: translateX(20px); }
.context-menu { position: fixed; z-index: 200; background: var(--bg-2);
  border-radius: 16px; box-shadow: 0 8px 30px rgba(0,0,0,0.2);
  padding: 6px; min-width: 160px; animation: fadeIn 0.15s; }
.context-menu button { display: flex; align-items: center; gap: 10px;
  width: 100%; padding: 10px 14px; border-radius: 12px; font-size: 14px;
  color: var(--text); text-align: start; transition: background 0.15s; }
.context-menu button:hover { background: rgba(139,92,246,0.1); }
.context-menu button.danger { color: #ef4444; }
.context-menu button i { width: 18px; }
@media (max-width: 768px) {
  .sidebar { max-width: 100%; position: absolute; inset: 0; }
  .chat-panel { position: absolute; inset: 0; transform: translateX(100%);
    transition: transform 0.3s ease; z-index: 6; }
  .app.show-chat .chat-panel { transform: translateX(0); }
  .app.show-chat .sidebar { transform: translateX(-100%); }
  [dir="rtl"] .app.show-chat .sidebar { transform: translateX(100%); }
  .back-btn { display: flex; }
  .fab { bottom: 24px; }
}
@media (min-width: 769px) { .back-btn { display: none !important; } }
</style>
<div class="app" id="app">
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="sidebar-logo"><i class="fa-solid fa-comment-dots"></i></div>
      <div class="sidebar-title">{{ t.app_name }}</div>
      <button class="icon-btn" onclick="openSettings()"><i class="fa-solid fa-gear"></i></button>
    </div>
    <div class="search-bar">
      <div class="search-wrap">
        <i class="fa-solid fa-magnifying-glass"></i>
        <input class="search-input" id="searchInput" placeholder="{{ t.search_placeholder }}" oninput="onSearchInput(this.value)">
      </div>
    </div>
    <div class="chat-list" id="chatList"></div>
    <button class="fab" onclick="openNewChat()"><i class="fa-solid fa-plus"></i></button>
  </aside>
  <main class="chat-panel" id="chatPanel">
    <div class="empty-state" id="emptyState">
      <div class="logo-badge-big"><i class="fa-solid fa-comment-dots"></i></div>
      <div style="font-weight:600; font-size:16px;">{{ t.select_chat }}</div>
    </div>
    <div id="chatActive" style="display:none; flex:1; flex-direction:column; min-height:0;">
      <div class="chat-header">
        <button class="icon-btn back-btn" onclick="closeChat()"><i class="fa-solid fa-arrow-{{ 'right' if lang=='fa' else 'left' }}"></i></button>
        <div class="avatar" id="chatAvatar"></div>
        <div class="chat-header-info">
          <div class="chat-header-name" id="chatName"></div>
          <div class="chat-header-status" id="chatStatus"></div>
        </div>
        <button class="icon-btn" onclick="openChatMenu()"><i class="fa-solid fa-ellipsis-vertical"></i></button>
      </div>
      <div class="messages" id="messages"></div>
      <div class="input-bar">
        <textarea class="input-box" id="msgInput" rows="1" placeholder="{{ t.type_message }}" oninput="onTyping()" onkeydown="onMsgKey(event)"></textarea>
        <button class="send-btn" onclick="sendMessage()"><i class="fa-solid fa-paper-plane"></i></button>
      </div>
    </div>
  </main>
</div>
<div class="modal-overlay" id="modalOverlay" onclick="if(event.target===this)closeModal()">
  <div class="modal" id="modalContent"></div>
</div>
<script src="https://cdn.socket.io/4.7.5/socket.io.min.js"></script>
<script>
const T = {{ t|tojson }};
const ME = {{ user.id }};
const LANG = "{{ lang }}";
const app = document.getElementById('app');
let state = { chats: [], activeChat: null, activeChatInfo: null,
  typingTimer: null, typingUsers: {}, lastSenderId: null };

function initials(n) {
  if (!n) return '?';
  return n.trim().split(/\\s+/).slice(0,2).map(w=>w[0]).join('').toUpperCase();
}
function el(h) { const d = document.createElement('div'); d.innerHTML = h.trim(); return d.firstChild; }
function esc(s) { return (s||'').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

const socket = io();
socket.on('presence', d => {
  if (state.activeChatInfo && state.activeChatInfo.other_id === d.user_id) {
    state.activeChatInfo.online = d.online; updateHeaderStatus();
  }
  loadChats();
});
socket.on('new_message', m => {
  if (state.activeChat && state.activeChat === m.chat_id) {
    appendMessage(m);
    if (m.sender_id !== ME) socket.emit('mark_read', {chat_id: m.chat_id});
  }
  loadChats();
});
socket.on('user_typing', d => {
  if (d.chat_id !== state.activeChat) return;
  state.typingUsers[d.user_id] = 1; updateHeaderStatus();
  clearTimeout(window['tt_'+d.user_id]);
  window['tt_'+d.user_id] = setTimeout(()=>{
    delete state.typingUsers[d.user_id]; updateHeaderStatus();
  }, 2500);
});
socket.on('messages_read', d => {
  if (d.chat_id !== state.activeChat) return;
  document.querySelectorAll('.message-bubble.mine .ticks').forEach(t => {
    t.classList.add('read'); t.innerHTML = '<i class="fa-solid fa-check-double"></i>';
  });
});
socket.on('message_deleted', d => {
  if (d.chat_id !== state.activeChat) return;
  const n = document.querySelector('[data-msg-id="'+d.msg_id+'"]');
  if (n) {
    if (d.mode === 'all') {
      const b = n.querySelector('.message-bubble');
      if (b) b.innerHTML = '<span class="deleted-msg"><i class="fa-solid fa-ban"></i> ...</span>';
    } else n.remove();
  }
});

async function loadChats() {
  const r = await fetch('/api/chats');
  state.chats = await r.json();
  renderChats();
}
function renderChats() {
  const box = document.getElementById('chatList');
  if (!state.chats.length) {
    box.innerHTML = '<div style="padding:40px 20px;text-align:center;color:var(--text-2);font-size:14px;">'+esc(T.empty_chats)+'</div>';
    return;
  }
  box.innerHTML = '';
  state.chats.forEach(c => {
    box.appendChild(el(
      '<div class="chat-item '+(state.activeChat===c.id?'active':'')+'" onclick="openChat('+c.id+')">'+
        '<div class="avatar" style="background:linear-gradient(135deg, '+c.color+', '+c.color+'cc)">'+initials(c.name)+'</div>'+
        (c.online && !c.is_group ? '<span class="online-dot"></span>' : '')+
        '<div class="chat-info"><div class="chat-name">'+esc(c.name)+(c.is_group?' <i class="fa-solid fa-users" style="font-size:11px;color:var(--text-2);"></i>':'')+'</div>'+
        '<div class="chat-preview">'+esc(c.preview||'')+'</div></div>'+
        '<div class="chat-meta"><span class="chat-time">'+esc(c.time||'')+'</span></div>'+
      '</div>'));
  });
}

async function openChat(id) {
  state.activeChat = id; state.lastSenderId = null;
  app.classList.add('show-chat');
  document.getElementById('emptyState').style.display = 'none';
  document.getElementById('chatActive').style.display = 'flex';
  const r = await fetch('/api/messages/' + id);
  const data = await r.json();
  state.activeChatInfo = data.chat;
  const av = document.getElementById('chatAvatar');
  av.textContent = initials(data.chat.name);
  av.style.background = 'linear-gradient(135deg, '+data.chat.color+', '+data.chat.color+'cc)';
  document.getElementById('chatName').textContent = data.chat.name;
  updateHeaderStatus();
  renderMessages(data.messages);
  socket.emit('mark_read', {chat_id: id});
  renderChats();
}
function closeChat() { app.classList.remove('show-chat'); state.activeChat = null; }
function updateHeaderStatus() {
  const e = document.getElementById('chatStatus');
  if (!e || !state.activeChatInfo) return;
  if (Object.keys(state.typingUsers).length) {
    e.textContent = T.typing; e.className = 'chat-header-status typing';
  } else {
    e.className = 'chat-header-status';
    e.textContent = state.activeChatInfo.is_group
      ? (state.activeChatInfo.member_count + ' ' + T.members)
      : (state.activeChatInfo.online ? T.online : T.offline);
  }
}
function renderMessages(msgs) {
  const box = document.getElementById('messages'); box.innerHTML = '';
  if (!msgs.length) {
    box.innerHTML = '<div style="text-align:center;color:var(--text-2);padding:40px;font-size:14px;">'+esc(T.no_messages)+'</div>';
    return;
  }
  let ld = null; state.lastSenderId = null;
  msgs.forEach(m => {
    if (m.date && m.date !== ld) { ld = m.date; box.appendChild(el('<div class="day-divider">'+m.date+'</div>')); }
    appendMessage(m, false);
  });
  scrollDown();
}
function appendMessage(m, animate) {
  const box = document.getElementById('messages');
  const hint = box.querySelector('div[style*="text-align:center"]');
  if (hint) hint.remove();
  if (m.deleted) {
    if (m.sender_id !== ME) return;
    box.appendChild(el('<div class="msg-row mine" data-msg-id="'+m.id+'"><div class="message-bubble mine"><span class="deleted-msg"><i class="fa-solid fa-ban"></i> ...</span></div></div>'));
    scrollDown(); return;
  }
  const mine = m.sender_id === ME;
  const showSender = state.activeChatInfo && state.activeChatInfo.is_group && !mine && state.lastSenderId !== m.sender_id;
  state.lastSenderId = m.sender_id;
  const row = document.createElement('div');
  row.className = 'msg-row ' + (mine?'mine':'theirs');
  row.dataset.msgId = m.id;
  row.innerHTML = '<div class="message-bubble '+(mine?'mine':'theirs')+'">'+
    (showSender?'<div class="sender-name">'+esc(m.sender_name)+'</div>':'')+
    '<div>'+esc(m.text)+'</div>'+
    '<div class="msg-meta"><span>'+esc(m.time||'')+'</span>'+
    (mine?'<span class="ticks '+(m.is_read?'read':'')+'"><i class="fa-solid '+(m.is_read?'fa-check-double':'fa-check')+'"></i></span>':'')+
    '</div></div>';
  row.addEventListener('contextmenu', e => { e.preventDefault(); showContext(e, m, mine); });
  let tm; row.addEventListener('touchstart', e => { tm = setTimeout(()=>showContext(e, m, mine), 500); }, {passive:true});
  row.addEventListener('touchend', () => clearTimeout(tm));
  row.addEventListener('touchmove', () => clearTimeout(tm));
  box.appendChild(row);
  if (animate) scrollDown();
}
function scrollDown() {
  const b = document.getElementById('messages');
  requestAnimationFrame(()=> b.scrollTop = b.scrollHeight);
}
function sendMessage() {
  const inp = document.getElementById('msgInput');
  const t = inp.value.trim();
  if (!t || !state.activeChat) return;
  socket.emit('send_message', { chat_id: state.activeChat, text: t });
  inp.value = ''; inp.style.height = 'auto';
}
function onMsgKey(e) { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); } }
function onTyping() {
  const inp = document.getElementById('msgInput');
  inp.style.height = 'auto';
  inp.style.height = Math.min(inp.scrollHeight, 120) + 'px';
  if (!state.activeChat) return;
  clearTimeout(state.typingTimer);
  state.typingTimer = setTimeout(()=> socket.emit('typing', {chat_id: state.activeChat}), 300);
}
function showContext(e, msg, mine) {
  document.querySelectorAll('.context-menu').forEach(n=>n.remove());
  const menu = document.createElement('div');
  menu.className = 'context-menu';
  menu.innerHTML = '<button onclick="deleteMsg('+msg.id+',\\'me\\')"><i class="fa-solid fa-trash"></i>'+esc(T.delete_for_me)+'</button>'+
    (mine?'<button class="danger" onclick="deleteMsg('+msg.id+',\\'all\\')"><i class="fa-solid fa-trash-can"></i>'+esc(T.delete_for_all)+'</button>':'');
  document.body.appendChild(menu);
  const x = (e.touches && e.touches[0]) ? e.touches[0].clientX : e.clientX;
  const y = (e.touches && e.touches[0]) ? e.touches[0].clientY : e.clientY;
  menu.style.left = Math.min(x, window.innerWidth - 180) + 'px';
  menu.style.top = Math.min(y, window.innerHeight - 120) + 'px';
  setTimeout(()=>{
    document.addEventListener('click', function c(){ menu.remove(); document.removeEventListener('click', c); });
  }, 50);
}
async function deleteMsg(id, mode) {
  document.querySelectorAll('.context-menu').forEach(n=>n.remove());
  await fetch('/api/delete_message/' + id, { method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({mode}) });
  if (mode === 'me') { const n = document.querySelector('[data-msg-id="'+id+'"]'); if (n) n.remove(); }
}

let sTimer;
function onSearchInput(q) {
  clearTimeout(sTimer);
  if (!q.trim()) { loadChats(); return; }
  sTimer = setTimeout(async () => {
    const r = await fetch('/api/search_users?q=' + encodeURIComponent(q));
    const users = await r.json();
    const box = document.getElementById('chatList'); box.innerHTML = '';
    if (!users.length) {
      box.innerHTML = '<div style="padding:30px;text-align:center;color:var(--text-2);font-size:13px;">—</div>';
      return;
    }
    users.forEach(u => {
      box.appendChild(el('<div class="chat-item" onclick="startChat('+u.id+')">'+
        '<div class="avatar" style="background:linear-gradient(135deg, '+u.color+', '+u.color+'cc)">'+initials(u.name)+'</div>'+
        '<div class="chat-info"><div class="chat-name">'+esc(u.name)+'</div>'+
        '<div class="chat-preview">@'+esc(u.username)+'</div></div>'+
        '<i class="fa-solid fa-comment" style="color:#8B5CF6;"></i></div>'));
    });
  }, 250);
}
async function startChat(uid) {
  const r = await fetch('/api/start_chat/' + uid, {method:'POST'});
  const d = await r.json();
  document.getElementById('searchInput').value = '';
  await loadChats(); openChat(d.chat_id);
}

function openModal(h) {
  document.getElementById('modalContent').innerHTML = h;
  document.getElementById('modalOverlay').classList.add('active');
}
function closeModal() { document.getElementById('modalOverlay').classList.remove('active'); }

function openNewChat() {
  openModal('<div class="modal-title"><span>'+esc(T.new_chat)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    '<div class="form-group"><input class="form-input" id="newChatSearch" placeholder="'+esc(T.search_users)+'" oninput="searchNewChat(this.value)"></div>'+
    '<div id="newChatResults" style="max-height:400px;overflow-y:auto;margin-bottom:12px;"></div>'+
    '<button class="btn-secondary" onclick="openNewGroup()"><i class="fa-solid fa-users"></i> '+esc(T.new_group)+'</button>');
  searchNewChat('');
}
let nTimer;
function searchNewChat(q) {
  clearTimeout(nTimer);
  nTimer = setTimeout(async () => {
    const r = await fetch('/api/search_users?q=' + encodeURIComponent(q || 'a'));
    const users = await r.json();
    const box = document.getElementById('newChatResults');
    if (!users.length) {
      box.innerHTML = '<div style="padding:20px;text-align:center;color:var(--text-2);font-size:13px;">—</div>';
      return;
    }
    box.innerHTML = '';
    users.forEach(u => {
      box.appendChild(el('<div class="user-result" onclick="startChat('+u.id+');closeModal()">'+
        '<div class="avatar" style="background:linear-gradient(135deg, '+u.color+', '+u.color+'cc)">'+initials(u.name)+'</div>'+
        '<div><div class="name">'+esc(u.name)+'</div><div class="username">@'+esc(u.username)+'</div></div></div>'));
    });
  }, 200);
}

let gSel = [];
function openNewGroup() {
  gSel = [];
  openModal('<div class="modal-title"><span>'+esc(T.new_group)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.group_name)+'</label>'+
    '<input class="form-input" id="gName" placeholder="'+esc(T.group_name)+'"></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.add_member)+'</label>'+
    '<input class="form-input" id="gSearch" placeholder="'+esc(T.search_users)+'" oninput="searchGroupUsers(this.value)"></div>'+
    '<div id="gSelected" style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;"></div>'+
    '<div id="gResults" style="max-height:300px;overflow-y:auto;margin-bottom:12px;"></div>'+
    '<button class="btn-primary" onclick="createGroup()">'+esc(T.create)+'</button>');
  searchGroupUsers('');
}
let gTimer;
function searchGroupUsers(q) {
  clearTimeout(gTimer);
  gTimer = setTimeout(async () => {
    const r = await fetch('/api/search_users?q=' + encodeURIComponent(q || 'a'));
    const users = await r.json();
    const box = document.getElementById('gResults');
    if (!users.length) { box.innerHTML = ''; return; }
    box.innerHTML = '';
    users.forEach(u => {
      const selected = gSel.find(x => x.id === u.id);
      box.appendChild(el('<div class="user-result" onclick="toggleGroupUser('+u.id+', \\''+esc(u.name).replace(/'/g,"")+'\\', \\''+u.color+'\\')">'+
        '<div class="avatar" style="background:linear-gradient(135deg, '+u.color+', '+u.color+'cc)">'+initials(u.name)+'</div>'+
        '<div style="flex:1"><div class="name">'+esc(u.name)+'</div><div class="username">@'+esc(u.username)+'</div></div>'+
        '<i class="fa-solid '+(selected?'fa-circle-check':'fa-circle-plus')+'" style="color:#8B5CF6;"></i></div>'));
    });
  }, 200);
}
function toggleGroupUser(id, name, color) {
  const i = gSel.findIndex(x => x.id === id);
  if (i >= 0) gSel.splice(i, 1); else gSel.push({id, name, color});
  renderGSelected();
  searchGroupUsers(document.getElementById('gSearch').value);
}
function renderGSelected() {
  const box = document.getElementById('gSelected'); box.innerHTML = '';
  gSel.forEach(u => {
    box.appendChild(el('<div style="display:flex;align-items:center;gap:6px;background:rgba(139,92,246,0.15);padding:6px 12px;border-radius:16px;font-size:13px;">'+
      '<span>'+esc(u.name)+'</span>'+
      '<i class="fa-solid fa-xmark" style="cursor:pointer;color:#8B5CF6;" onclick="toggleGroupUser('+u.id+',\\'\\',\\'\\');"></i></div>'));
  });
}
async function createGroup() {
  const name = document.getElementById('gName').value.trim();
  if (!name || !gSel.length) return;
  const r = await fetch('/api/create_group', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({name, members: gSel.map(u => u.id)})});
  const d = await r.json();
  closeModal(); await loadChats();
  if (d.chat_id) openChat(d.chat_id);
}

function openChatMenu() {
  if (!state.activeChatInfo) return;
  const info = state.activeChatInfo;
  const rows = info.is_group ? info.members.map(m =>
    '<div class="user-result"><div class="avatar" style="width:36px;height:36px;font-size:14px;background:linear-gradient(135deg, '+m.color+', '+m.color+'cc)">'+initials(m.name)+'</div>'+
    '<div class="name">'+esc(m.name)+'</div></div>').join('') : '';
  openModal('<div class="modal-title"><span>'+esc(T.chats)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    (info.is_group ? '<div class="form-group"><label class="form-label">'+esc(T.members)+' ('+info.member_count+')</label>'+
    '<div style="max-height:200px;overflow-y:auto;">'+rows+'</div></div>'+
    '<button class="btn-secondary" onclick="addMemberPrompt()"><i class="fa-solid fa-user-plus"></i> '+esc(T.add_member)+'</button>' : ''));
}
function addMemberPrompt() {
  openModal('<div class="modal-title"><span>'+esc(T.add_member)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    '<div class="form-group"><input class="form-input" id="aSearch" placeholder="'+esc(T.search_users)+'" oninput="searchAddM(this.value)"></div>'+
    '<div id="aResults" style="max-height:400px;overflow-y:auto;"></div>');
  searchAddM('');
}
let aTimer;
function searchAddM(q) {
  clearTimeout(aTimer);
  aTimer = setTimeout(async () => {
    const r = await fetch('/api/search_users?q=' + encodeURIComponent(q || 'a'));
    const users = await r.json();
    const box = document.getElementById('aResults');
    if (!users.length) { box.innerHTML = ''; return; }
    box.innerHTML = '';
    users.forEach(u => {
      box.appendChild(el('<div class="user-result" onclick="addM('+u.id+')">'+
        '<div class="avatar" style="background:linear-gradient(135deg, '+u.color+', '+u.color+'cc)">'+initials(u.name)+'</div>'+
        '<div><div class="name">'+esc(u.name)+'</div><div class="username">@'+esc(u.username)+'</div></div></div>'));
    });
  }, 200);
}
async function addM(uid) {
  if (!state.activeChat) return;
  await fetch('/api/add_member/' + state.activeChat, {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({user_id: uid})});
  closeModal(); openChat(state.activeChat);
}

async function openSettings() {
  const r = await fetch('/api/me');
  const me = await r.json();
  const colors = ['#8B5CF6','#7C3AED','#A78BFA','#9333EA','#7E22CE','#C084FC','#A855F7','#6D28D9'];
  openModal('<div class="modal-title"><span>'+esc(T.settings)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    '<div class="profile-header"><div class="avatar" id="setAv" style="background:linear-gradient(135deg, '+me.avatar_color+', '+me.avatar_color+'cc)">'+initials(me.full_name||me.username)+'</div>'+
    '<div style="font-weight:700;font-size:16px;">'+esc(me.full_name||me.username)+'</div>'+
    '<div style="color:var(--text-2);font-size:13px;">@'+esc(me.username)+'</div></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.full_name)+'</label>'+
    '<input class="form-input" id="setName" value="'+esc(me.full_name||'')+'"></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.bio)+'</label>'+
    '<textarea class="form-input" id="setBio" rows="2">'+esc(me.bio||'')+'</textarea></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.profile)+'</label>'+
    '<div class="color-picker">'+colors.map(c => '<div class="color-dot '+(c===me.avatar_color?'selected':'')+'" style="background:'+c+'" onclick="pickColor(\\''+c+'\\', this)"></div>').join('')+'</div></div>'+
    '<button class="btn-primary" onclick="saveProfile()">'+esc(T.save)+'</button>'+
    '<div style="height:1px;background:var(--border);margin:20px 0;"></div>'+
    '<div class="toggle-row"><div class="toggle-label"><i class="fa-solid fa-moon"></i> '+esc(T.theme)+'</div>'+
    '<div class="switch '+(me.theme==='dark'?'on':'')+'" onclick="toggleTheme(this)"></div></div>'+
    '<div class="toggle-row"><div class="toggle-label"><i class="fa-solid fa-globe"></i> '+esc(T.language)+'</div>'+
    '<button class="btn-secondary" style="width:auto;padding:6px 14px;margin:0;font-size:12px;" onclick="toggleLang()">'+(me.language==='fa'?'EN':'FA')+'</button></div>'+
    '<div style="height:1px;background:var(--border);margin:20px 0;"></div>'+
    '<button class="btn-secondary" onclick="openChangePassword()"><i class="fa-solid fa-lock"></i> '+esc(T.change_password)+'</button>'+
    '<button class="btn-secondary" style="color:#ef4444;" onclick="window.location.href=\\'/logout\\'"><i class="fa-solid fa-right-from-bracket"></i> '+esc(T.logout)+'</button>');
}
let pickedColor = null;
function pickColor(c, elm) {
  pickedColor = c;
  document.querySelectorAll('.color-dot').forEach(d => d.classList.remove('selected'));
  elm.classList.add('selected');
  const av = document.getElementById('setAv');
  if (av) av.style.background = 'linear-gradient(135deg, '+c+', '+c+'cc)';
}
async function saveProfile() {
  const p = {full_name: document.getElementById('setName').value.trim(),
    bio: document.getElementById('setBio').value.trim()};
  if (pickedColor) p.avatar_color = pickedColor;
  await fetch('/api/update_profile', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify(p)});
  pickedColor = null; closeModal(); loadChats();
}
async function toggleTheme(elm) {
  elm.classList.toggle('on');
  const dark = elm.classList.contains('on');
  document.documentElement.setAttribute('data-theme', dark?'dark':'light');
  localStorage.setItem('peyk-theme', dark?'dark':'light');
  await fetch('/api/update_profile', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({theme: dark?'dark':'light'})});
}
async function toggleLang() {
  const nl = LANG==='fa'?'en':'fa';
  await fetch('/api/update_profile', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({language: nl})});
  location.reload();
}
function openChangePassword() {
  openModal('<div class="modal-title"><span>'+esc(T.change_password)+'</span>'+
    '<button class="modal-close" onclick="closeModal()"><i class="fa-solid fa-xmark"></i></button></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.current_password)+'</label>'+
    '<input type="password" class="form-input" id="curPwd"></div>'+
    '<div class="form-group"><label class="form-label">'+esc(T.new_password)+'</label>'+
    '<input type="password" class="form-input" id="newPwd"></div>'+
    '<button class="btn-primary" onclick="changePassword()">'+esc(T.save)+'</button>');
}
async function changePassword() {
  const cur = document.getElementById('curPwd').value;
  const nw = document.getElementById('newPwd').value;
  const r = await fetch('/api/change_password', {method:'POST',
    headers:{'Content-Type':'application/json'}, body: JSON.stringify({current: cur, new: nw})});
  if (r.ok) { closeModal(); toast(T.password_changed); } else toast(T.error_password);
}
function toast(msg) {
  const t = el('<div style="position:fixed;bottom:30px;left:50%;transform:translateX(-50%);background:#8B5CF6;color:white;padding:10px 20px;border-radius:20px;font-size:13px;z-index:999;box-shadow:0 4px 16px rgba(139,92,246,0.4);">'+esc(msg)+'</div>');
  document.body.appendChild(t);
  setTimeout(()=>{ t.style.opacity='0'; t.style.transition='opacity 0.3s'; setTimeout(()=>t.remove(), 300); }, 2000);
}

(function init() {
  const sv = localStorage.getItem('peyk-theme');
  document.documentElement.setAttribute('data-theme', sv || '{{ user.theme or "light" }}');
  loadChats();
})();
</script>
</body>
</html>
"""

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    print("=" * 50)
    print("Peyk running on http://127.0.0.1:5000")
    print("=" * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
