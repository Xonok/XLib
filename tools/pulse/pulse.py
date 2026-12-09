#!/usr/bin/env python3
"""pulse — local, append-only activity recorder.

The point is to capture broad raw signals now, so questions that are not yet
formulated can be answered later.  Analysis is deliberately not part of this
tool: it writes events, and every answer is a query.

What is recorded (all local, no network):
  * X11 active window, title, class, pid/comm, workspace, idle time
  * screensaver blank/lock/unblank events
  * herdr snapshots for every live session: focus, tabs, panes, agent status,
    pane cwd and agent session ids
  * opencode session/message metadata (role, seq, times, data length, tokens,
    cost, model) — message content is never read
  * git commits across configured roots
  * changed files under configured roots (paths and mtimes only)
  * Firefox/Chromium visit metadata (url, title, visit time)
  * the hand-kept work log (day start/stop, computed segments, plan line)
  * taskview rows (id, status, title, due, category, tags, importance)
  * a 15 s heartbeat with the active window, idle time, herdr focus, load,
    memory and battery

What is not recorded: keystrokes, clipboard, message bodies, terminal output,
screenshots, audio, or anything sent off the machine.

Usage:
  pulse run            # daemon (also the default)
  pulse run --once     # one collection pass, for testing
  pulse status         # database summary
  pulse tail [-n 20]   # recent events
  pulse install        # config, ~/.local/bin/pulse, XFCE autostart, start
  pulse selftest       # parser/diff checks

Config: ~/.config/pulse/config.json (created by install; machine paths live
there, never in this file).  Database: ~/.local/share/pulse/events.db.
"""

import argparse,csv,fcntl,json,logging,os,re,shutil,signal,sqlite3,subprocess,sys,tempfile,threading,time
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from queue import Empty,Full,Queue

SCHEMA_VERSION = 1
HOME = Path.home()
DEFAULT_DB = HOME / '.local/share/pulse/events.db'
DEFAULT_CONFIG = HOME / '.config/pulse/config.json'
DEFAULT_LOG = HOME / '.local/share/pulse/pulse.log'
SETTLE = 0.2

DEFAULT_POLL = {
	'x11_title': 2.0,
	'idle': 5.0,
	'input': 1.0,
	'sample': 15.0,
	'herdr': 10.0,
	'opencode': 10.0,
	'git': 90.0,
	'fs': 300.0,
	'browser': 60.0,
	'handlog': 60.0,
	'tasks': 60.0,
}

DEFAULT_EXCLUDE = [
	'.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build',
	'target', '.cache', '.ruff_cache', '.mypy_cache', '.pytest_cache', '.tox',
	'.idea', '.vscode', '.next', '.angular', 'coverage', 'tmp', 'Temp',
]

CONFIG_TEMPLATE = {
	'git_roots': [],
	'fs_roots': [],
	'fs_exclude': DEFAULT_EXCLUDE,
	'handlog_globs': ['~/Desktop/work-*.txt'],
	'herdr_sessions': 'auto',
	'opencode_db': str(HOME / '.local/share/opencode/opencode.db'),
	'tasks_csv': str(HOME / '.local/share/taskview/tasks.csv'),
	'poll': DEFAULT_POLL,
}

STOP = threading.Event()
RUNTIME = {'window': {}, 'workspace': None, 'herdr': {}, 'lock': threading.Lock()}
NOW = lambda: int(time.time() * 1000)

def log_init(path):
	path.parent.mkdir(parents=True, exist_ok=True)
	fmt = logging.Formatter('%(asctime)s %(levelname)s %(name)s: %(message)s')
	root = logging.getLogger()
	root.setLevel(logging.INFO)
	fh = RotatingFileHandler(path, maxBytes=5 * 1024 * 1024, backupCount=2)
	fh.setFormatter(fmt)
	root.addHandler(fh)
	if sys.stderr.isatty():
		sh = logging.StreamHandler(sys.stderr)
		sh.setFormatter(fmt)
		root.addHandler(sh)
	return logging.getLogger('pulse')

def deep_merge(base, extra):
	for key, value in extra.items():
		if isinstance(value, dict) and isinstance(base.get(key), dict):
			deep_merge(base[key], value)
		else:
			base[key] = value
	return base

def load_config(path):
	cfg = json.loads(json.dumps(CONFIG_TEMPLATE))
	if path.exists():
		deep_merge(cfg, json.loads(path.read_text()))
	cfg['poll'] = {**DEFAULT_POLL, **cfg.get('poll', {})}
	return cfg

def expand(path):
	return str(Path(os.path.expanduser(str(path))))

def iso(ts_ms):
	return datetime.fromtimestamp(ts_ms / 1000).astimezone().isoformat(timespec='seconds')

def run(cmd, timeout=10):
	try:
		proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
		return proc.returncode, proc.stdout, proc.stderr
	except (OSError, subprocess.TimeoutExpired) as exc:
		return -1, '', str(exc)

class Store:
	"""One SQLite connection, one writer thread, append-only event rows."""

	def __init__(self, path):
		path.parent.mkdir(parents=True, exist_ok=True)
		os.chmod(path.parent, 0o700)
		self.lock = threading.RLock()
		self.conn = sqlite3.connect(str(path), check_same_thread=False, timeout=10)
		self.conn.execute('PRAGMA journal_mode=WAL')
		self.conn.execute('PRAGMA synchronous=NORMAL')
		self.conn.execute('PRAGMA busy_timeout=5000')
		self._schema()
		try:
			os.chmod(path, 0o600)
		except OSError:
			pass
		self.q = Queue(maxsize=20000)
		self.writer = threading.Thread(target=self._write_loop, name='writer', daemon=True)
		self.writer.start()

	def _schema(self):
		with self.lock:
			self.conn.executescript('''
				CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
				CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL);
				CREATE TABLE IF NOT EXISTS event (
					id INTEGER PRIMARY KEY,
					ts_ms INTEGER NOT NULL,
					rec_ms INTEGER NOT NULL,
					source TEXT NOT NULL,
					kind TEXT NOT NULL,
					key TEXT,
					data TEXT NOT NULL
				);
				CREATE INDEX IF NOT EXISTS event_ts ON event(ts_ms);
				CREATE INDEX IF NOT EXISTS event_source_kind ON event(source, kind, ts_ms);
				CREATE INDEX IF NOT EXISTS event_key ON event(key, ts_ms);
			''')
			row = self.conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
			if row is None:
				self.conn.execute("INSERT INTO meta(key,value) VALUES('schema_version',?)", (str(SCHEMA_VERSION),))
			elif int(row[0]) != SCHEMA_VERSION:
				raise SystemExit(f'pulse: database schema {row[0]} != {SCHEMA_VERSION}; refusing to write')
			self.conn.commit()

	def emit(self, source, kind, key=None, data=None, ts_ms=None):
		item = (int(ts_ms if ts_ms is not None else NOW()), NOW(), source, kind,
			str(key) if key is not None else None,
			json.dumps(data or {}, ensure_ascii=False, separators=(',', ':')))
		while True:
			try:
				self.q.put_nowait(item)
				return
			except Full:
				time.sleep(0.05)

	def _write_loop(self):
		batch = []
		while True:
			try:
				item = self.q.get(timeout=0.5)
			except Empty:
				if batch:
					with self.lock:
						self.conn.executemany(
							'INSERT INTO event(ts_ms,rec_ms,source,kind,key,data) VALUES(?,?,?,?,?,?)',
							batch)
						self.conn.commit()
					batch = []
				continue
			if item is None:
				if batch:
					with self.lock:
						self.conn.executemany(
							'INSERT INTO event(ts_ms,rec_ms,source,kind,key,data) VALUES(?,?,?,?,?,?)',
							batch)
						self.conn.commit()
				return
			batch.append(item)
			if len(batch) >= 200:
				with self.lock:
					self.conn.executemany(
						'INSERT INTO event(ts_ms,rec_ms,source,kind,key,data) VALUES(?,?,?,?,?,?)',
						batch)
					self.conn.commit()
				batch = []

	def flush(self):
		self.q.put(None)
		self.writer.join(timeout=10)

	def state_get(self, key, default=None):
		with self.lock:
			row = self.conn.execute('SELECT value FROM state WHERE key=?', (key,)).fetchone()
			return row[0] if row else default

	def state_set(self, key, value):
		with self.lock:
			self.conn.execute(
				'INSERT INTO state(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',
				(key, str(value)))
			self.conn.commit()

	def seen(self, source, keys):
		"""Return the subset of keys already present for source."""
		out = set()
		with self.lock:
			for i in range(0, len(keys), 500):
				chunk = keys[i:i + 500]
				marks = ','.join('?' for _ in chunk)
				rows = self.conn.execute(
					f'SELECT key FROM event WHERE source=? AND key IN ({marks})', [source, *chunk]).fetchall()
				out.update(r[0] for r in rows)
		return out

	def counts(self):
		with self.lock:
			return self.conn.execute(
				'SELECT source, kind, count(*) FROM event GROUP BY source, kind ORDER BY source, kind').fetchall()

	def last(self, n=20):
		with self.lock:
			return self.conn.execute(
				'SELECT ts_ms, source, kind, key, data FROM event ORDER BY id DESC LIMIT ?', (n,)).fetchall()

def parse_xprop(text):
	props = {}
	for line in (text or '').splitlines():
		m = re.match(r'^([A-Za-z0-9_]+)\([^)]*\) = (.*)$', line)
		if not m:
			continue
		key, raw = m.group(1), m.group(2).strip()
		if key == 'WM_CLASS':
			quoted = re.findall(r'"([^"]*)"', raw)
			props['class'] = quoted[0] if quoted else raw
			props['class2'] = quoted[1] if len(quoted) > 1 else None
		elif key == '_NET_WM_NAME':
			props['title'] = raw.strip('"')
		elif key == '_NET_WM_PID':
			try:
				props['pid'] = int(raw)
			except ValueError:
				props['pid'] = None
		elif key == '_NET_WM_WINDOW_TYPE':
			props['window_type'] = raw
		elif key == '_NET_WM_STATE':
			props['state'] = raw
		elif key == '_NET_WM_DESKTOP':
			props['desktop'] = raw
	return props

def xprop_props(window_id):
	rc, out, _ = run(['xprop', '-id', window_id, 'WM_CLASS', '_NET_WM_NAME', '_NET_WM_PID',
		'_NET_WM_WINDOW_TYPE', '_NET_WM_STATE', '_NET_WM_DESKTOP'], timeout=3)
	if rc != 0:
		return {}
	return parse_xprop(out)

def proc_comm(pid):
	if not pid:
		return None
	try:
		return Path(f'/proc/{pid}/comm').read_text().strip()
	except OSError:
		return None

class Collector(threading.Thread):
	name = 'collector'
	poll_key = None
	interval = 30.0

	def __init__(self, store, cfg):
		super().__init__(name=self.name, daemon=True)
		self.store = store
		self.cfg = cfg
		self.interval = float(cfg.get('poll', {}).get(self.poll_key or self.name, self.interval))
		self.log = logging.getLogger(f'pulse.{self.name}')

	def emit(self, kind, key=None, data=None, ts_ms=None, source=None):
		self.store.emit(source or self.name, kind, key, data, ts_ms)

	def tick(self):
		raise NotImplementedError

	def run(self):
		self.log.info('started')
		while not STOP.is_set():
			started = time.time()
			try:
				self.tick()
			except Exception as exc: # keep one bad source from stopping the rest
				self.log.exception('tick failed')
				self.emit('error', data={'collector': self.name, 'error': str(exc)[:1000]})
			spent = time.time() - started
			STOP.wait(max(0.1, self.interval - spent))
		self.log.info('stopped')

	def close(self):
		pass

class X11Collector(Collector):
	"""Streams _NET_ACTIVE_WINDOW and _NET_CURRENT_DESKTOP, polls the active title."""

	name = 'x11'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.lock = threading.Lock()
		self.active = None
		self.title = None
		self.procs = []

	def _set_window(self, window_id, why):
		if window_id in (None, '0x0'):
			with self.lock:
				self.active = None
				self.title = None
			RUNTIME['window'] = {}
			self.emit('focus', key=None, data={'why': why, 'window': None})
			return
		with self.lock:
			if window_id == self.active:
				return
		props = xprop_props(window_id)
		comm = proc_comm(props.get('pid'))
		window = {'id': window_id, 'class': props.get('class'), 'title': props.get('title'),
			'pid': props.get('pid'), 'comm': comm, 'window_type': props.get('window_type'),
			'state': props.get('state'), 'desktop': props.get('desktop')}
		with self.lock:
			self.active = window_id
			self.title = props.get('title')
		with RUNTIME['lock']:
			RUNTIME['window'] = window
		self.emit('focus', key=window_id, data={'why': why, **window})

	def _root_spy(self, prop, interval):
		cmd = ['xprop', '-root', '-spy', prop]
		proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
		self.procs.append(proc)
		for line in proc.stdout:
			if STOP.is_set():
				break
			if prop == '_NET_ACTIVE_WINDOW':
				m = re.search(r'window id # (0x[0-9a-fA-F]+)', line)
				if m:
					with self.lock:
						same = m.group(1) == self.active
					if not same:
						self._set_window(m.group(1), 'active-window')
			elif prop == '_NET_CURRENT_DESKTOP':
				m = re.search(r'=\s*(\d+)', line)
				if m:
					RUNTIME['workspace'] = int(m.group(1))
					self.emit('workspace', key=m.group(1), data={'desktop': int(m.group(1))})
		proc.wait()

	def _seed_workspace(self):
		_rc, out, _ = run(['xprop', '-root', '_NET_CURRENT_DESKTOP'], timeout=3)
		m = re.search(r'=\s*(\d+)', out or '')
		if m:
			value = int(m.group(1))
			RUNTIME['workspace'] = value
			self.emit('workspace', key=str(value), data={'desktop': value})

	def run(self):
		self.log.info('started')
		threads = [
			threading.Thread(target=self._root_spy, args=('_NET_ACTIVE_WINDOW', None), daemon=True),
			threading.Thread(target=self._root_spy, args=('_NET_CURRENT_DESKTOP', None), daemon=True),
			threading.Thread(target=self._title_loop, daemon=True),
		]
		for thread in threads:
			thread.start()
		# seed the current state without waiting for a change
		_rc, out, _ = run(['xprop', '-root', '_NET_ACTIVE_WINDOW'], timeout=3)
		m = re.search(r'window id # (0x[0-9a-fA-F]+)', out or '')
		if m:
			self._set_window(m.group(1), 'seed')
		self._seed_workspace()
		while not STOP.is_set():
			STOP.wait(1)
		for proc in self.procs:
			try:
				proc.terminate()
			except OSError:
				pass
		self.log.info('stopped')

	def _title_loop(self):
		while not STOP.is_set():
			STOP.wait(self.cfg['poll']['x11_title'])
			with self.lock:
				window_id = self.active
			if not window_id:
				continue
			props = xprop_props(window_id)
			title = props.get('title')
			with self.lock:
				changed = title != self.title
				self.title = title
			if changed:
				self.emit('title', key=window_id, data={'id': window_id, 'title': title})
				with RUNTIME['lock']:
					if RUNTIME['window'].get('id') == window_id:
						RUNTIME['window']['title'] = title

class InputAccumulator:
	"""Count raw input activity; never keep key identities, text or coordinates."""

	def __init__(self):
		self.lock = threading.Lock()
		self.reset()

	def reset(self):
		self.keys = 0
		self.buttons = {}
		self.motion_events = 0
		self.motion_px = 0.0
		self.current = None

	def feed(self, line):
		with self.lock:
			stripped = line.strip()
			if stripped.startswith('EVENT type'):
				self._finish()
				m = re.match(r'EVENT type (\d+) \(([^)]+)\)', stripped)
				if m:
					self.current = {'type': int(m.group(1)), 'detail': None, 'vals': {}}
				return
			if self.current is None:
				return
			if stripped.startswith('detail:'):
				try:
					self.current['detail'] = int(stripped.split(':', 1)[1].strip())
				except ValueError:
					pass
			elif stripped.startswith('valuators:'):
				return
			else:
				m = re.match(r'^(\d+):\s+(-?[\d.]+)', stripped)
				if m:
					self.current['vals'][int(m.group(1))] = float(m.group(2))
			if not stripped:
				self._finish()

	def _finish(self):
		current, self.current = self.current, None
		if not current:
			return
		if current['type'] == 13:
			self.keys += 1
		elif current['type'] == 15 and current['detail'] is not None:
			button = str(current['detail'])
			self.buttons[button] = self.buttons.get(button, 0) + 1
		elif current['type'] == 17:
			dx = current['vals'].get(0, 0.0)
			dy = current['vals'].get(1, 0.0)
			self.motion_events += 1
			self.motion_px += (dx * dx + dy * dy) ** 0.5

	def take(self):
		with self.lock:
			buttons = dict(self.buttons)
			snap = {
				'keys': self.keys,
				'buttons': buttons,
				'clicks': sum(buttons.get(str(b), 0) for b in (1, 2, 3)),
				'scroll': {'up': buttons.get('4', 0), 'down': buttons.get('5', 0),
					'left': buttons.get('6', 0), 'right': buttons.get('7', 0)},
				'motion_events': self.motion_events,
				'motion_px': round(self.motion_px, 1),
			}
			self.reset()
			return snap

class InputCollector(Collector):
	"""`xinput test-xi2 --root`, aggregated into 15 s activity counts."""

	name = 'input'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.acc = InputAccumulator()

	def run(self):
		self.log.info('started')
		threading.Thread(target=self._sampler, daemon=True).start()
		while not STOP.is_set():
			try:
				proc = subprocess.Popen(['xinput', 'test-xi2', '--root'],
					stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
			except OSError as exc:
				self.emit('error', data={'collector': self.name, 'error': str(exc)})
				STOP.wait(30)
				continue
			for line in proc.stdout:
				if STOP.is_set():
					break
				self.acc.feed(line)
			proc.terminate()
			STOP.wait(2)
		self.log.info('stopped')

	def _sampler(self):
		while not STOP.is_set():
			STOP.wait(self.interval)
			self.emit('sample', data=self.acc.take())

class SampleCollector(Collector):
	"""15 s heartbeat: the backbone for attendance, away and concurrency."""

	name = 'pulse'
	poll_key = 'sample'
	start_delay = 2.0

	def run(self):
		# let the X11 and herdr collectors seed their first state
		STOP.wait(self.start_delay)
		super().run()

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.away = False

	def _idle_ms(self):
		_rc, out, _ = run(['xprintidle'], timeout=2)
		try:
			return int(out.strip())
		except (ValueError, AttributeError):
			return None

	def _battery(self):
		out = {}
		for supply in Path('/sys/class/power_supply').glob('*'):
			try:
				kind = (supply / 'type').read_text().strip()
				if kind == 'Battery':
					out['capacity'] = int((supply / 'capacity').read_text().strip())
					out['status'] = (supply / 'status').read_text().strip()
				elif kind == 'Mains':
					out['ac_online'] = (supply / 'online').read_text().strip() == '1'
			except (OSError, ValueError):
				continue
		return out

	def _mem_available_kb(self):
		try:
			for line in Path('/proc/meminfo').read_text().splitlines():
				if line.startswith('MemAvailable:'):
					return int(line.split()[1])
		except OSError:
			pass
		return None

	def tick(self):
		idle = self._idle_ms()
		with RUNTIME['lock']:
			window = dict(RUNTIME['window'])
			workspace = RUNTIME['workspace']
			herdr = json.loads(json.dumps(RUNTIME['herdr']))
		sample = {
			'window': {k: window.get(k) for k in ('id', 'class', 'comm', 'pid') if window.get(k) is not None},
			'workspace': workspace,
			'idle_ms': idle,
			'herdr': herdr,
			'load': list(os.getloadavg()),
			'mem_available_kb': self._mem_available_kb(),
			'battery': self._battery(),
		}
		self.emit('sample', data=sample)
		away = idle is not None and idle >= 120000
		if away != self.away:
			self.away = away
			self.emit('away' if away else 'back', data={'idle_ms': idle})

class ScreensaverCollector(Collector):
	name = 'screensaver'

	def run(self):
		self.log.info('started')
		try:
			proc = subprocess.Popen(['xscreensaver-command', '-watch'],
				stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
		except OSError as exc:
			self.emit('error', data={'collector': self.name, 'error': str(exc)})
			return
		for line in proc.stdout:
			if STOP.is_set():
				break
			event = line.strip().split()[0].lower() if line.strip() else ''
			if event:
				self.emit(event, data={'line': line.strip()})
		proc.terminate()
		self.log.info('stopped')

def herdr_sessions(cfg):
	base = Path(os.path.expanduser('~/.config/herdr'))
	out = []
	if (base / 'herdr.sock').exists():
		out.append('')
	for sock in (base / 'sessions').glob('*/herdr.sock'):
		out.append(sock.parent.name)
	if cfg.get('herdr_sessions') not in (None, 'auto', ['auto']):
		wanted = cfg['herdr_sessions']
		if isinstance(wanted, str):
			wanted = [wanted]
		out = [name for name in out if name in wanted]
	return out

def herdr_snapshot(session):
	cmd = ['herdr'] + (['--session', session] if session else []) + ['api', 'snapshot']
	rc, out, err = run(cmd, timeout=8)
	if rc != 0:
		return None, err.strip() or f'exit {rc}'
	try:
		payload = json.loads(out)
		return payload['result']['snapshot'], None
	except (ValueError, KeyError) as exc:
		return None, str(exc)

class HerdrDiffer:
	"""Turn two snapshots into a small set of change events."""

	def __init__(self):
		self.prev = None

	def diff(self, snap):
		if snap is None:
			return []
		events = []
		tabs = {t['tab_id']: t for t in snap.get('tabs', [])}
		panes = {p['pane_id']: p for p in snap.get('panes', [])}
		workspaces = {w['workspace_id']: w for w in snap.get('workspaces', [])}
		focus = (snap.get('focused_workspace_id'), snap.get('focused_tab_id'), snap.get('focused_pane_id'))
		if self.prev is None:
			events.append(('snapshot', None, {
				'workspaces': [{k: w.get(k) for k in ('workspace_id', 'label', 'focused', 'tab_count')} for w in workspaces.values()],
				'tabs': [{k: t.get(k) for k in ('tab_id', 'workspace_id', 'label', 'number', 'focused', 'agent_status', 'pane_count')} for t in tabs.values()],
				'panes': [{k: p.get(k) for k in ('pane_id', 'tab_id', 'workspace_id', 'cwd', 'focused', 'agent', 'agent_status', 'agent_session', 'terminal_title')} for p in panes.values()],
				'focus': {'workspace_id': focus[0], 'tab_id': focus[1], 'pane_id': focus[2]},
			}))
		else:
			old_focus, old_tabs, old_panes = self.prev
			if focus != old_focus:
				events.append(('focus', focus[1], {
					'workspace_id': focus[0], 'tab_id': focus[1], 'pane_id': focus[2],
					'tab_label': tabs.get(focus[1], {}).get('label'),
					'workspace_label': workspaces.get(focus[0], {}).get('label'),
					'pane_cwd': panes.get(focus[2], {}).get('cwd'),
					'agent_status': panes.get(focus[2], {}).get('agent_status'),
				}))
			for tab_id, tab in tabs.items():
				old = old_tabs.get(tab_id)
				if old is None:
					events.append(('tab', tab_id, {'op': 'create', 'label': tab.get('label'),
						'workspace_id': tab.get('workspace_id'), 'number': tab.get('number')}))
				elif old.get('label') != tab.get('label'):
					events.append(('tab', tab_id, {'op': 'rename', 'from': old.get('label'), 'to': tab.get('label')}))
			for tab_id in old_tabs.keys() - tabs.keys():
				events.append(('tab', tab_id, {'op': 'close', 'label': old_tabs[tab_id].get('label')}))
			for pane_id, pane in panes.items():
				old = old_panes.get(pane_id)
				if old is None:
					events.append(('pane', pane_id, {'op': 'create', 'tab_id': pane.get('tab_id'),
						'cwd': pane.get('cwd'), 'agent': pane.get('agent'), 'terminal_title': pane.get('terminal_title')}))
				else:
					if old.get('cwd') != pane.get('cwd'):
						events.append(('pane', pane_id, {'op': 'cwd', 'from': old.get('cwd'), 'to': pane.get('cwd')}))
					if old.get('terminal_title') != pane.get('terminal_title'):
						events.append(('pane', pane_id, {'op': 'title', 'from': old.get('terminal_title'), 'to': pane.get('terminal_title')}))
					if old.get('agent_status') != pane.get('agent_status') or old.get('agent_session') != pane.get('agent_session'):
						events.append(('agent', pane_id, {'op': 'status',
							'from': old.get('agent_status'), 'to': pane.get('agent_status'),
							'agent': pane.get('agent'), 'session': pane.get('agent_session'),
							'tab_id': pane.get('tab_id'), 'cwd': pane.get('cwd')}))
			for pane_id in old_panes.keys() - panes.keys():
				events.append(('pane', pane_id, {'op': 'close', 'tab_id': old_panes[pane_id].get('tab_id')}))
		self.prev = (focus, {k: dict(v) for k, v in tabs.items()}, {k: dict(v) for k, v in panes.items()})
		return events

class HerdrCollector(Collector):
	name = 'herdr'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.sessions = herdr_sessions(cfg)
		self.differs = {name: HerdrDiffer() for name in self.sessions}
		self.failures = {}
		self.log.info('sessions: %s', [name or '(default)' for name in self.sessions])

	def tick(self):
		for name in self.sessions:
			snap, err = herdr_snapshot(name)
			label = name or 'default'
			if snap is None:
				last = self.failures.get(name, 0)
				if time.time() - last > 600:
					self.failures[name] = time.time()
					self.emit('error', data={'session': label, 'error': err})
				continue
			for kind, key, data in self.differs[name].diff(snap):
				self.emit(kind, key=key, data={'session': label, **data})
			panes = snap.get('panes', [])
			working = sum(1 for p in panes if p.get('agent_status') == 'working')
			focused_tab = next((t for t in snap.get('tabs', []) if t.get('tab_id') == snap.get('focused_tab_id')), {})
			with RUNTIME['lock']:
				RUNTIME['herdr'][label] = {
					'workspace_id': snap.get('focused_workspace_id'),
					'tab_id': snap.get('focused_tab_id'),
					'tab_label': focused_tab.get('label'),
					'pane_id': snap.get('focused_pane_id'),
					'pane_cwd': next((p.get('cwd') for p in panes if p.get('pane_id') == snap.get('focused_pane_id')), None),
					'working_agents': working,
					'tabs': len(snap.get('tabs', [])),
				}

class OpencodeCollector(Collector):
	name = 'opencode'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.db = Path(expand(cfg['opencode_db']))
		if not self.db.exists():
			self.log.warning('database not found: %s', self.db)
		self.watermarks = False

	def _conn(self):
		return sqlite3.connect(f'file:{self.db.as_posix()}?mode=ro', uri=True, timeout=5)

	def tick(self):
		if not self.db.exists():
			return
		conn = self._conn()
		try:
			conn.execute('PRAGMA query_only=ON')
			if self.watermarks is False:
				row = conn.execute('SELECT coalesce(max(rowid),0), coalesce(max(time_updated),0) FROM session_message').fetchone()
				msg_rowid = int(self.store.state_get('opencode.message_rowid', row[0]))
				session_ms = int(self.store.state_get('opencode.session_ms', row[1]))
				self.watermarks = (msg_rowid, session_ms)
			msg_rowid, session_ms = self.watermarks
			rows = conn.execute(
				'SELECT rowid, id, session_id, type, seq, time_created, time_updated, length(data) '
				'FROM session_message WHERE rowid > ? ORDER BY rowid LIMIT 500', (msg_rowid,)).fetchall()
			for row in rows:
				self.emit('message', key=row[1], data={
					'rowid': row[0], 'id': row[1], 'session_id': row[2], 'type': row[3], 'seq': row[4],
					'time_created': row[5], 'time_updated': row[6], 'len': row[7]})
			if rows:
				msg_rowid = rows[-1][0]
				self.store.state_set('opencode.message_rowid', msg_rowid)
			sessions = conn.execute(
				'SELECT id, parent_id, directory, title, agent, model, time_created, time_updated, '
				'cost, tokens_input, tokens_output, tokens_reasoning, tokens_cache_read, tokens_cache_write '
				'FROM session_v2 WHERE time_updated > ? ORDER BY time_updated LIMIT 200', (session_ms,)).fetchall()
			for row in sessions:
				self.emit('session', key=row[0], data={
					'id': row[0], 'parent_id': row[1], 'directory': row[2],
					'title': (row[3] or '')[:200], 'agent': row[4], 'model': row[5],
					'time_created': row[6], 'time_updated': row[7], 'cost': row[8],
					'tokens_input': row[9], 'tokens_output': row[10], 'tokens_reasoning': row[11],
					'tokens_cache_read': row[12], 'tokens_cache_write': row[13]})
			if sessions:
				session_ms = max(r[7] for r in sessions)
				self.store.state_set('opencode.session_ms', session_ms)
			self.watermarks = (msg_rowid, session_ms)
		finally:
			conn.close()

def find_repos(roots, max_depth=4):
	exclude = set(DEFAULT_EXCLUDE)
	out = []
	for root in roots:
		root = Path(expand(root))
		if not root.exists():
			continue
		base_depth = len(root.parts)
		for dirpath, dirnames, filenames in os.walk(root):
			here = Path(dirpath)
			if '.git' in dirnames or '.git' in filenames:
				out.append(str(here))
			depth = len(here.parts) - base_depth
			if depth >= max_depth:
				dirnames[:] = []
			else:
				dirnames[:] = [d for d in dirnames if d not in exclude and d != '.git']
	return sorted(set(out))

class GitCollector(Collector):
	name = 'git'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.repos = find_repos(cfg.get('git_roots', []))
		self.log.info('repos: %d', len(self.repos))
		self.known = None

	def tick(self):
		if self.known is None:
			self.known = set()
			for repo in self.repos:
				rc, out, _ = run(['git', '-C', repo, 'log', '--all', '-n', '100',
					'--pretty=format:%H%x1f%at%x1f%an%x1f%s%x1f%D'], timeout=15)
				if rc == 0:
					for line in out.splitlines():
						parts = line.split('\x1f')
						if parts and len(parts) >= 2:
							self.known.add((repo, parts[0]))
			self.log.info('known commits: %d', len(self.known))
		for repo in self.repos:
			rc, out, _ = run(['git', '-C', repo, 'log', '--all', '-n', '60',
				'--pretty=format:%H%x1f%at%x1f%an%x1f%s%x1f%D'], timeout=15)
			if rc != 0:
				continue
			for line in out.splitlines():
				parts = line.split('\x1f')
				if len(parts) < 2:
					continue
				key = (repo, parts[0])
				if key in self.known:
					continue
				self.known.add(key)
				try:
					ts = int(parts[1]) * 1000
				except ValueError:
					ts = NOW()
				self.emit('commit', key=parts[0], ts_ms=ts, data={
					'repo': repo, 'hash': parts[0], 'author_ts': parts[1],
					'author': parts[2] if len(parts) > 2 else None,
					'subject': parts[3] if len(parts) > 3 else None,
					'refs': parts[4] if len(parts) > 4 else None})

class FsCollector(Collector):
	name = 'fs'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.roots = [Path(expand(r)) for r in cfg.get('fs_roots', [])]
		self.exclude = set(cfg.get('fs_exclude', DEFAULT_EXCLUDE))
		self.seen = {}

	def _prune(self):
		if len(self.seen) > 400000:
			self.seen.clear()

	def tick(self):
		cutoff = time.time() - max(180.0, self.interval * 2)
		emitted = 0
		scanned = 0
		for root in self.roots:
			if not root.exists():
				continue
			base_depth = len(root.parts)
			for dirpath, dirnames, filenames in os.walk(root):
				dirnames[:] = [d for d in dirnames if d not in self.exclude]
				if len(Path(dirpath).parts) - base_depth >= 8:
					dirnames[:] = []
				for name in filenames:
					path = Path(dirpath) / name
					try:
						st = path.stat()
					except OSError:
						continue
					scanned += 1
					if st.st_mtime < cutoff:
						continue
					mark = (str(path), st.st_mtime_ns)
					if mark in self.seen:
						continue
					self.seen[mark] = st.st_mtime
					emitted += 1
					self.emit('file', key=str(path), ts_ms=int(st.st_mtime * 1000), data={
						'path': str(path), 'mtime_ns': st.st_mtime_ns, 'size': st.st_size})
		self._prune()
		self.emit('scan', data={'files_seen': scanned, 'files_emitted': emitted, 'roots': len(self.roots)})

def parse_profiles_ini(path):
	"""Return {profile_name: profile_path} from a Firefox profiles.ini."""
	out = {}
	section = None
	name = None
	for raw in Path(path).read_text(errors='replace').splitlines():
		line = raw.strip()
		if line.startswith('['):
			section = line.strip('[]')
			name = None
			continue
		if section and section.startswith('Profile') and '=' in line:
			key, value = (part.strip() for part in line.split('=', 1))
			if key == 'Name':
				name = value
			elif key == 'Path' and name:
				out[name] = value
	return out

def chrome_ms(visit_time_us):
	return int(visit_time_us / 1000 - 11644473600000)

def firefox_profiles():
	base = Path.home() / '.mozilla/firefox'
	profiles = parse_profiles_ini(base / 'profiles.ini')
	running = set()
	_rc, out, _ = run(['ps', '-eo', 'args'], timeout=3)
	for line in (out or '').splitlines():
		m = re.search(r'firefox(?:-esr)?\s+-p\s+(\S+)', line)
		if m:
			running.add(m.group(1))
	paths = []
	for name, rel in profiles.items():
		path = (base / rel).resolve()
		if path.exists() and (not running or name in running):
			paths.append((name, path))
	return paths or [(name, (base / rel).resolve()) for name, rel in profiles.items() if (base / rel).exists()][:1]

def sqlite_copy(src, dst_dir, tag):
	"""Copy a live SQLite database plus its WAL/SHM siblings."""
	dst = Path(dst_dir) / f'{tag}.sqlite'
	for suffix in ('', '-wal', '-shm'):
		source = Path(str(src) + suffix)
		if source.exists():
			shutil.copy2(source, str(dst) + suffix)
	return dst

class BrowserCollector(Collector):
	name = 'browser'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.marks = {}

	def _changed(self, key, files):
		sig = tuple((str(p), p.stat().st_mtime_ns) for p in files if p.exists())
		old = self.marks.get(key)
		self.marks[key] = sig
		return old is None or old != sig

	def tick(self):
		self._firefox()
		self._chromium()

	def _firefox(self):
		for name, profile in firefox_profiles():
			db = profile / 'places.sqlite'
			if not db.exists():
				continue
			key = f'firefox:{name}'
			if not self._changed(key, [db, Path(str(db) + '-wal')]):
				continue
			last = int(self.store.state_get(f'browser.{key}.last', 0))
			with tempfile.TemporaryDirectory(prefix='pulse-ff-') as tmp:
				copy = sqlite_copy(db, tmp, 'places')
				try:
					conn = sqlite3.connect(f'file:{copy.as_posix()}?mode=ro', uri=True, timeout=5)
					conn.execute('PRAGMA query_only=ON')
					if last == 0:
						last = conn.execute('SELECT coalesce(max(id),0) FROM moz_historyvisits').fetchone()[0] - 200
					rows = conn.execute(
						'SELECT v.id, p.url, p.title, v.visit_date, v.visit_type '
						'FROM moz_historyvisits v JOIN moz_places p ON p.id=v.place_id '
						'WHERE v.id > ? ORDER BY v.id LIMIT 500', (last,)).fetchall()
					conn.close()
				except sqlite3.Error as exc:
					self.emit('error', data={'browser': 'firefox', 'profile': name, 'error': str(exc)})
					continue
			for row in rows:
				self.emit('visit', key=str(row[0]), ts_ms=row[3] // 1000, data={
					'browser': 'firefox', 'profile': name, 'id': row[0], 'url': row[1],
					'title': row[2], 'visit_date_us': row[3], 'visit_type': row[4]})
			if rows:
				self.store.state_set(f'browser.{key}.last', rows[-1][0])

	def _chromium(self):
		candidates = []
		for base in (Path.home() / '.config/google-chrome', Path.home() / '.config/chromium',
			Path.home() / '.config/BraveSoftware/Brave-Browser'):
			if base.exists():
				for history in base.glob('*/History'):
					candidates.append((history.parent.name, history))
		for name, history in candidates:
			key = f'chromium:{name}'
			if not self._changed(key, [history]):
				continue
			last = int(self.store.state_get(f'browser.{key}.last', 0))
			with tempfile.TemporaryDirectory(prefix='pulse-cr-') as tmp:
				copy = sqlite_copy(history, tmp, 'History')
				try:
					conn = sqlite3.connect(f'file:{copy.as_posix()}?mode=ro', uri=True, timeout=5)
					conn.execute('PRAGMA query_only=ON')
					if last == 0:
						last = conn.execute('SELECT coalesce(max(id),0) FROM visits').fetchone()[0] - 200
					rows = conn.execute(
						'SELECT v.id, u.url, u.title, v.visit_time, v.transition '
						'FROM visits v JOIN urls u ON u.id=v.url '
						'WHERE v.id > ? ORDER BY v.id LIMIT 500', (last,)).fetchall()
					conn.close()
				except sqlite3.Error as exc:
					self.emit('error', data={'browser': 'chromium', 'profile': name, 'error': str(exc)})
					continue
			for row in rows:
				ts = chrome_ms(row[3])
				self.emit('visit', key=str(row[0]), ts_ms=ts, data={
					'browser': 'chromium', 'profile': name, 'id': row[0], 'url': row[1],
					'title': row[2], 'visit_time_us': row[3], 'transition': row[4]})
			if rows:
				self.store.state_set(f'browser.{key}.last', rows[-1][0])

def parse_minutes(value):
	m = re.match(r'(\d{1,2})(?::(\d{2}))?', value)
	if not m:
		return None
	return int(m.group(1)) * 60 + int(m.group(2) or 0)

def parse_handlog_text(text, year, month):
	"""Return day records from one work-<month>.txt file.

	Segments are summed: Started/Continued -> next Stopped/Break.  A day with
	a morning and an evening block therefore counts its two blocks, not the gap.
	"""
	days = {}
	current = None
	for raw in text.splitlines():
		m = re.match(r'^\s*(\d{1,2})(?:\s*-\s*(\d{1,2}))?\s*$', raw)
		if m:
			current = int(m.group(1))
			days.setdefault(current, [])
			continue
		if current is not None:
			days[current].append(raw.rstrip())
	out = []
	for day, block in sorted(days.items()):
		segments = []
		start = None
		plan = None
		flags = []
		for line in block:
			if line.strip().lower().startswith('plan:'):
				plan = line.split(':', 1)[1].strip()[:200]
			for word in ('sick', "didn't work", 'exemption', 'holiday', 'meeting', 'teaching', 'taught'):
				if word in line.lower() and word not in flags:
					flags.append(word)
			m = re.search(r'(?:Started|Continued)(?:\s+at)?\s+(\d{1,2}(?::\d{2})?)', line, re.IGNORECASE)
			if m:
				value = parse_minutes(m.group(1))
				if value is not None:
					if start is not None and value > start:
						segments.append((start, value))
					start = value
				continue
			m = re.search(r'(?:Stopped(?:\s+[\w-]+)*|Break)\s+at\s+(\d{1,2}(?::\d{2})?)', line, re.IGNORECASE)
			if m:
				value = parse_minutes(m.group(1))
				if start is not None and value is not None and value >= start:
					segments.append((start, value))
				start = None
		if not segments:
			continue
		total = sum(b - a for a, b in segments)
		out.append({
			'date': f'{year:04d}-{month:02d}-{day:02d}',
			'start': segments[0][0], 'stop': segments[-1][1],
			'segments': segments, 'minutes': total,
			'plan': plan, 'flags': flags,
		})
	return out

def handlog_files(cfg):
	paths = []
	for pattern in cfg.get('handlog_globs', []):
		pattern = expand(pattern)
		paths.extend(Path('/').glob(pattern.lstrip('/')))
	seen = set()
	out = []
	for path in paths:
		if path in seen or not path.is_file():
			continue
		seen.add(path)
		out.append(path)
	return sorted(out)

class HandlogCollector(Collector):
	name = 'handlog'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.files = handlog_files(cfg)
		self.log.info('files: %s', [str(p) for p in self.files])

	def tick(self):
		for path in self.files:
			m = re.search(r'work-([a-z]+)\.txt$', path.name)
			if not m:
				continue
			month_name = m.group(1)
			months = ['january', 'february', 'march', 'april', 'may', 'june', 'july',
				'august', 'september', 'october', 'november', 'december']
			if month_name not in months:
				continue
			month = months.index(month_name) + 1
			year = None
			parent = path.parent.name
			if parent.isdigit() and len(parent) == 4:
				year = int(parent)
			year = year or datetime.fromtimestamp(path.stat().st_mtime).year
			try:
				text = path.read_text(errors='replace')
			except OSError:
				continue
			for record in parse_handlog_text(text, year, month):
				mark = json.dumps(record, sort_keys=True)
				state_key = f'handlog.{path}.{record["date"]}'
				if self.store.state_get(state_key) == mark:
					continue
				self.store.state_set(state_key, mark)
				self.emit('day', key=record['date'], data={**record, 'file': str(path)})

class TasksCollector(Collector):
	name = 'tasks'

	def __init__(self, store, cfg):
		super().__init__(store, cfg)
		self.path = Path(expand(cfg['tasks_csv']))
		self.lines = None
		self.rows = {}

	def _parse(self, line):
		parts = next(csv.reader([line]))
		if len(parts) < 9 or not parts[0].isdigit():
			return None
		return {'id': int(parts[0]), 'status': parts[1], 'title': parts[2], 'due_ts': parts[3],
			'chg_ts': parts[4], 'category': parts[5], 'tags': parts[6], 'importance': parts[7],
			'queued_on': parts[9] if len(parts) > 9 else ''}

	def _snapshot(self, lines):
		self.rows = {}
		for line in lines:
			if line.startswith(('//', 'id,')):
				continue
			row = self._parse(line)
			if row:
				self.rows[row['id']] = row
		for row in self.rows.values():
			self.emit('snapshot', key=row['id'], data=row)
		self.lines = len(lines)
		self.store.state_set('tasks.lines', len(lines))

	def tick(self):
		if not self.path.exists():
			return
		lines = self.path.read_text(errors='replace').splitlines()
		if self.lines is None:
			stored = int(self.store.state_get('tasks.lines', 0) or 0)
			if stored <= 0 or stored > len(lines):
				self._snapshot(lines)
			else:
				self.lines = stored
			if self.lines is not None:
				return
		if len(lines) <= self.lines:
			return
		for line in lines[self.lines:]:
			if line.startswith(('//', 'id,')):
				continue
			row = self._parse(line)
			if not row:
				continue
			self.rows[row['id']] = row
			self.emit('row', key=row['id'], data=row)
		self.lines = len(lines)
		self.store.state_set('tasks.lines', self.lines)

def install_config(path, git_roots, fs_roots, handlog_globs):
	cfg = {
		'git_roots': git_roots,
		'fs_roots': fs_roots,
		'handlog_globs': handlog_globs,
		'opencode_db': str(HOME / '.local/share/opencode/opencode.db'),
		'tasks_csv': str(HOME / '.local/share/taskview/tasks.csv'),
		'herdr_sessions': 'auto',
		'poll': DEFAULT_POLL,
	}
	path.parent.mkdir(parents=True, exist_ok=True)
	if path.exists():
		print(f'config exists, left alone: {path}')
	else:
		path.write_text(json.dumps(cfg, indent=2) + '\n')
		os.chmod(path, 0o600)
		print(f'wrote {path}')
	return cfg

def pulse_running(launcher):
	_rc, out, _ = run(['ps', '-eo', 'args'], timeout=3)
	markers = (f'{launcher} run', f'{launcher}-service')
	return any(any(marker in line for marker in markers) for line in (out or '').splitlines())

def install(args):
	data_dir = Path(expand(args.db)).parent
	data_dir.mkdir(parents=True, exist_ok=True)
	os.chmod(data_dir, 0o700)
	cfg_path = Path(expand(args.config))
	git_roots = args.git_root or [str(HOME / 'GitHub')]
	fs_roots = args.fs_root or [str(HOME / 'Desktop'), str(HOME / 'Documents'), *git_roots]
	handlog_globs = args.handlog_glob or [str(HOME / 'Desktop/work-*.txt')]
	install_config(cfg_path, git_roots, fs_roots, handlog_globs)
	bindir = HOME / '.local/bin'
	bindir.mkdir(parents=True, exist_ok=True)
	launcher = bindir / 'pulse'
	target = Path(__file__).resolve()
	if launcher.exists() or launcher.is_symlink():
		if launcher.resolve() != target:
			print(f'launcher exists and points elsewhere, left alone: {launcher} -> {launcher.resolve()}')
	else:
		launcher.symlink_to(target)
		print(f'linked {launcher} -> {target}')
	service = bindir / 'pulse-service'
	service.write_text('\n'.join([
		'#!/bin/sh',
		'# Keep the recorder alive across crashes; a graceful exit stops the loop.',
		'while true; do',
		f'\t{launcher} run',
		'\tcode=$?',
		'\t[ "$code" -eq 0 ] && break',
		'\tsleep 5',
		'done',
		'',
	]))
	os.chmod(service, 0o700)
	if args.autostart:
		autostart = HOME / '.config/autostart/pulse.desktop'
		autostart.parent.mkdir(parents=True, exist_ok=True)
		autostart.write_text('\n'.join([
			'[Desktop Entry]',
			'Type=Application',
			'Name=pulse recorder',
			'Comment=Local, append-only activity recorder',
			f'Exec={service}',
			'Terminal=false',
			'X-GNOME-Autostart-enabled=true',
			'Hidden=false',
			'',
		]))
		os.chmod(autostart, 0o600)
		print(f'wrote {autostart}')
	if args.start:
		if pulse_running(launcher):
			print('already running; not starting another')
			return 0
		log = Path(expand(args.log))
		log.parent.mkdir(parents=True, exist_ok=True)
		with open(log, 'a') as handle:
			subprocess.Popen([str(service)], stdin=subprocess.DEVNULL,
				stdout=handle, stderr=handle, start_new_session=True)
		print(f'started; log: {log}')

def cmd_run(args):
	cfg_path = Path(expand(args.config))
	cfg = load_config(cfg_path)
	log = log_init(Path(expand(args.log)))
	log.info('pulse %s starting (db=%s)', 'once' if args.once else 'daemon', args.db)
	lock_path = Path(expand(args.db)).parent / 'pulse.lock'
	lock_path.parent.mkdir(parents=True, exist_ok=True)
	lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
	try:
		fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
	except OSError:
		print('pulse is already running')
		return 0
	store = Store(Path(expand(args.db)))
	store.emit('pulse', 'start', data={'pid': os.getpid(), 'once': args.once,
		'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip() if Path('/proc/sys/kernel/random/boot_id').exists() else None,
		'host': os.uname().nodename, 'python': sys.version.split()[0]})
	if args.once:
		collectors = [X11Collector, HerdrCollector, SampleCollector, OpencodeCollector,
			GitCollector, FsCollector, BrowserCollector, HandlogCollector, TasksCollector]
		for cls in collectors:
			collector = cls(store, cfg)
			if cls is X11Collector:
				_rc, out, _ = run(['xprop', '-root', '_NET_ACTIVE_WINDOW'], timeout=3)
				m = re.search(r'window id # (0x[0-9a-fA-F]+)', out or '')
				if m:
					collector._set_window(m.group(1), 'once')
				collector._seed_workspace()
				collector.close()
			elif cls is SampleCollector:
				collector.tick()
			else:
				collector.tick()
			log.info('once: %s done', collector.name)
			collector.close()
		store.flush()
		print(f'wrote one pass to {args.db}')
		return 0
	collectors = [X11Collector(store, cfg), InputCollector(store, cfg), SampleCollector(store, cfg), ScreensaverCollector(store, cfg),
		HerdrCollector(store, cfg), OpencodeCollector(store, cfg), GitCollector(store, cfg),
		FsCollector(store, cfg), BrowserCollector(store, cfg), HandlogCollector(store, cfg),
		TasksCollector(store, cfg)]
	for collector in collectors:
		collector.start()

	def stop_handler(signum, frame):
		log.info('signal %s, stopping', signum)
		STOP.set()

	signal.signal(signal.SIGTERM, stop_handler)
	signal.signal(signal.SIGINT, stop_handler)
	try:
		while not STOP.is_set():
			STOP.wait(1)
	finally:
		for collector in collectors:
			collector.join(timeout=5)
		store.emit('pulse', 'stop', data={'pid': os.getpid()})
		store.flush()
		log.info('stopped')
	return 0

def cmd_status(args):
	path = Path(expand(args.db))
	if not path.exists():
		print(f'no database: {path}')
		return 1
	conn = sqlite3.connect(f'file:{path.as_posix()}?mode=ro', uri=True)
	conn.execute('PRAGMA query_only=ON')
	print(f'database: {path}  ({path.stat().st_size / 1024 / 1024:.1f} MB)')
	first, last, count = conn.execute('SELECT min(ts_ms), max(ts_ms), count(*) FROM event').fetchone()
	print(f'events: {count}  from {iso(first)} to {iso(last)}' if count else 'events: 0')
	print('\nsource / kind / count:')
	for source, kind, n in conn.execute('SELECT source, kind, count(*) FROM event GROUP BY source, kind ORDER BY source, kind'):
		print(f'  {source:12} {kind:14} {n:8}')
	print('\nlast event per source:')
	for source, ts, kind in conn.execute('SELECT source, max(ts_ms), kind FROM event GROUP BY source ORDER BY max(ts_ms) DESC'):
		print(f'  {source:12} {iso(ts)}  {kind}')
	conn.close()
	return 0

def cmd_tail(args):
	path = Path(expand(args.db))
	if not path.exists():
		print(f'no database: {path}')
		return 1
	conn = sqlite3.connect(f'file:{path.as_posix()}?mode=ro', uri=True)
	rows = conn.execute('SELECT ts_ms, source, kind, key, data FROM event ORDER BY id DESC LIMIT ?', (args.n,)).fetchall()
	for ts, source, kind, key, data in reversed(rows):
		print(f'{iso(ts)}  {source:12} {kind:14} {key or "":28} {data[:160]}')
	conn.close()
	return 0

def selftest():
	failures = []

	def check(name, condition, detail=''):
		if condition:
			print(f'ok   {name}')
		else:
			print(f'FAIL {name} {detail}')
			failures.append(name)

	props = parse_xprop('WM_CLASS(STRING) = "kitty", "Kitty"\n_NET_WM_NAME(UTF8_STRING) = "Dreamer: Agents"\n_NET_WM_PID(CARDINAL) = 10946\n')
	check('xprop shape', props.get('class') == 'kitty' and props.get('pid') == 10946 and props.get('title') == 'Dreamer: Agents')

	log = parse_handlog_text('1\nStarted at 9.\nStopped at 13.\n2\nStarted at 10.\nBreak at 12.\nContinued at 14.\nStopped at 16.\n', 2026, 12)
	check('handlog segments', len(log) == 2 and log[0]['minutes'] == 240 and log[1]['minutes'] == 240, str(log))
	acc = InputAccumulator()
	for line in '''EVENT type 13 (RawKeyPress)
	    detail: 38
	    valuators:

	EVENT type 2 (KeyPress)
	    detail: 38
	    valuators:

	EVENT type 15 (RawButtonPress)
	    detail: 1
	    valuators:

	EVENT type 17 (RawMotion)
	    detail: 0
	    valuators:
	          0: 15.00 (15.00)
	          1: 8.00 (8.00)

'''.splitlines():
		acc.feed(line)
	snap = acc.take()
	check('input counts', snap['keys'] == 1 and snap['buttons'].get('1') == 1 and snap['clicks'] == 1 and snap['motion_events'] == 1 and snap['motion_px'] == 17.0, str(snap))

	tmp = Path(tempfile.mkdtemp(prefix='pulse-test-'))
	(tmp / 'profiles.ini').write_text('[Profile1]\nName=brainiac\nPath=44mi8436.brainiac\n')
	check('profiles.ini', parse_profiles_ini(tmp / 'profiles.ini').get('brainiac') == '44mi8436.brainiac')
	shutil.rmtree(tmp, ignore_errors=True)

	check('chrome time', chrome_ms(11644473600000000) == 0)

	snap1 = {'focused_workspace_id': 'w1', 'focused_tab_id': 't1', 'focused_pane_id': 'p1',
		'workspaces': [{'workspace_id': 'w1', 'label': 'w', 'focused': True, 'tab_count': 1}],
		'tabs': [{'tab_id': 't1', 'workspace_id': 'w1', 'label': 'a', 'number': 1, 'focused': True, 'agent_status': 'idle', 'pane_count': 1}],
		'panes': [{'pane_id': 'p1', 'tab_id': 't1', 'workspace_id': 'w1', 'cwd': '/x', 'focused': True, 'agent': 'opencode', 'agent_status': 'idle', 'agent_session': {'value': 'ses_1'}}]}
	snap2 = json.loads(json.dumps(snap1))
	snap2['tabs'][0]['agent_status'] = 'working'
	snap2['tabs'][0]['label'] = 'b'
	snap2['focused_tab_id'] = 't2'
	differ = HerdrDiffer()
	first = differ.diff(snap1)
	second = differ.diff(snap2)
	first_kinds = {kind for kind, _, _ in first}
	second_ops = {data.get('op') for kind, _, data in second if kind == 'tab'}
	check('herdr diff', len(first) == 1 and 'snapshot' in first_kinds and 'rename' in second_ops)

	row = next(csv.reader(['1,open,Review bundler end-to-end,1789299000,1788780600,,,high,desc,']))
	check('task row', len(row) == 10 and row[2] == 'Review bundler end-to-end' and row[7] == 'high')

	check('iso', iso(0).startswith('1970-01-01'))
	if failures:
		print(f'\n{len(failures)} failure(s)')
		return 1
	print('\nall checks passed')
	return 0

def main(argv=None):
	parser = argparse.ArgumentParser(prog='pulse', description='local append-only activity recorder')
	parser.add_argument('--db', default=str(DEFAULT_DB))
	parser.add_argument('--config', default=str(DEFAULT_CONFIG))
	parser.add_argument('--log', default=str(DEFAULT_LOG))
	sub = parser.add_subparsers(dest='command')
	run_p = sub.add_parser('run')
	run_p.add_argument('--once', action='store_true')
	sub.add_parser('status')
	tail_p = sub.add_parser('tail')
	tail_p.add_argument('-n', type=int, default=20)
	install_p = sub.add_parser('install')
	install_p.add_argument('--git-root', action='append')
	install_p.add_argument('--fs-root', action='append')
	install_p.add_argument('--handlog-glob', action='append')
	install_p.add_argument('--no-autostart', dest='autostart', action='store_false')
	install_p.add_argument('--no-start', dest='start', action='store_false')
	sub.add_parser('selftest')
	args = parser.parse_args(argv)
	args.command = args.command or 'run'
	if args.command == 'run':
		return cmd_run(args)
	if args.command == 'status':
		return cmd_status(args)
	if args.command == 'tail':
		return cmd_tail(args)
	if args.command == 'install':
		return install(args)
	if args.command == 'selftest':
		return selftest()
	parser.print_help()
	return 1

if __name__ == '__main__':
	sys.exit(main())
