"""Storage: Supabase (if SUPABASE_URL + SUPABASE_KEY are set) otherwise a local SQLite file."""
import os, json, sqlite3, datetime, requests

COLS = ['report_id', 'text', 'channel', 'district', 'has_photo', 'department', 'urgent', 'dept_confidence',
        'urgency_score', 'urgency_reasons', 'route', 'route_reasons', 'status', 'final_department',
        'final_urgent', 'created_at']

class Store:
    def __init__(self, sqlite_path='data/local.db'):
        self.url = os.getenv('SUPABASE_URL', '').rstrip('/')
        self.key = os.getenv('SUPABASE_KEY', '')
        self.sqlite_path = sqlite_path
        self.backend = 'supabase' if self.url and self.key else 'sqlite'
        if self.backend == 'sqlite':
            self._open_sqlite()

    def _open_sqlite(self):
        self.backend = 'sqlite'
        os.makedirs(os.path.dirname(self.sqlite_path) or '.', exist_ok=True)
        self.con = sqlite3.connect(self.sqlite_path, check_same_thread=False)
        self.con.execute('CREATE TABLE IF NOT EXISTS reports (id INTEGER PRIMARY KEY AUTOINCREMENT, '
                         + ', '.join(f'{c} TEXT' for c in COLS) + ')')

    def _fallback(self, err):
        # Supabase unreachable or table missing: keep the site working on the local database
        print(f'[db] Supabase error ({type(err).__name__}: {err}); switching to local SQLite at {self.sqlite_path}')
        self._open_sqlite()

    # --- Supabase REST helpers
    def _h(self, extra=None):
        h = {'apikey': self.key, 'Content-Type': 'application/json'}
        if self.key.startswith('eyJ'):  # legacy JWT anon/service keys also go in Authorization
            h['Authorization'] = f'Bearer {self.key}'
        # new keys (sb_publishable_... / sb_secret_...) only need the apikey header
        h.update(extra or {})
        return h

    def insert(self, row):
        """Save a report; returns its numeric id (ticket number)."""
        row = dict(row)
        row.setdefault('status', 'قيد الدراسة')
        row['created_at'] = datetime.datetime.now().isoformat(timespec='seconds')
        for k in ('urgency_reasons', 'route_reasons'):
            if isinstance(row.get(k), list):
                row[k] = '، '.join(row[k])
        row = {k: row.get(k) for k in COLS}
        if self.backend == 'supabase':
            try:
                r = requests.post(f'{self.url}/rest/v1/reports', headers=self._h({'Prefer': 'return=representation'}),
                                  json=row, timeout=15)
                r.raise_for_status()
                return int(r.json()[0]['id'])
            except Exception as e:
                self._fallback(e)
        cur = self.con.execute(f'INSERT INTO reports ({",".join(COLS)}) VALUES ({",".join("?" * len(COLS))})',
                               [None if v is None else str(v) for v in row.values()])
        self.con.commit()
        return int(cur.lastrowid)

    def list(self, status=None, limit=200):
        if self.backend == 'supabase':
            params = {'select': '*', 'order': 'id.desc', 'limit': str(limit)}
            if status:
                params['status'] = f'eq.{status}'
            try:
                r = requests.get(f'{self.url}/rest/v1/reports', params=params, headers=self._h(), timeout=15)
                r.raise_for_status()
                return r.json()
            except Exception as e:
                self._fallback(e)
        cur = self.con.execute('SELECT id, ' + ','.join(COLS) + ' FROM reports '
                               + ('WHERE status=? ' if status else '') + 'ORDER BY id DESC LIMIT ?',
                               ([status] if status else []) + [limit])
        return [dict(zip(['id'] + COLS, r)) for r in cur.fetchall()]

    def set_status(self, row_id, status, department=None):
        data = {'status': status}
        if department:
            data['final_department'] = department
        if self.backend == 'supabase':
            try:
                r = requests.patch(f'{self.url}/rest/v1/reports?id=eq.{int(row_id)}', headers=self._h(),
                                   json=data, timeout=15)
                r.raise_for_status()
                return
            except Exception as e:
                self._fallback(e)
        sets = ', '.join(f'{k}=?' for k in data)
        self.con.execute(f'UPDATE reports SET {sets} WHERE id=?', list(data.values()) + [int(row_id)])
        self.con.commit()
