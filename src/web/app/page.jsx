'use client';

import {useEffect, useState} from 'react';

async function api(path, options) {
  const response = await fetch('/api/' + path, {cache: 'no-store', ...options});
  if (!response.ok) throw new Error('操作を完了できませんでした（' + response.status + '）');
  return response.status === 204 ? null : response.json();
}

function json(method, data) {
  return {method, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)};
}

export default function Home() {
  const [user, setUser] = useState(undefined);
  const [assets, setAssets] = useState([]);
  const [selected, setSelected] = useState(null);
  const [users, setUsers] = useState(null);
  const [events, setEvents] = useState(null);
  const [register, setRegister] = useState(false);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api('auth/me').then(async profile => {
      setAssets(await api('assets'));
      setUser(profile);
    }).catch(() => setUser(null));
  }, []);

  async function run(action) {
    setBusy(true);
    setMessage('');
    try {
      await action();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  function submit(action) {
    return event => {
      event.preventDefault();
      const form = event.currentTarget;
      const data = new FormData(form);
      run(() => action(data, form));
    };
  }

  const canEdit = user && ['Editor', 'Admin'].includes(user.role);

  return <main>
    <header><h1>資料管理</h1>{user && <p>企業{user.tenant_id} · {user.username} · {user.role}</p>}</header>
    {message && <p role="status">{message}</p>}
    {user === undefined && <p>読み込み中</p>}
    {user === null && <section>
      <h2>{register ? 'ユーザー登録' : 'ログイン'}</h2>
      <form onSubmit={submit(async data => {
        const result = await api(register ? 'auth/register' : 'auth/login', json('POST', Object.fromEntries(data)));
        if (register) {
          setRegister(false);
          setMessage(result.message);
        } else {
          setAssets(await api('assets'));
          setUser(await api('auth/me'));
        }
      })}>
        <label>ユーザーID<input name="username" required autoComplete="username" /></label>
        <label>パスワード<input name="password" type="password" required minLength={12} autoComplete={register ? 'new-password' : 'current-password'} /></label>
        {register && <label>招待コード<input name="invite" required /></label>}
        <button disabled={busy}>{register ? '登録' : 'ログイン'}</button>
      </form>
      <button className="secondary" onClick={() => setRegister(!register)}>{register ? 'ログインへ' : '招待コードで登録'}</button>
    </section>}
    {user && <>
      <nav><button className="secondary" disabled={busy} onClick={() => run(async () => {
        await api('auth/logout', {method: 'POST'});
        setSelected(null); setAssets([]); setUsers(null); setEvents(null); setUser(null);
      })}>ログアウト</button></nav>
      <section>
        <h2>資料一覧</h2>
        {assets.length === 0 && <p>資料はありません。</p>}
        <ul>{assets.map(asset => <li key={asset.id}><button className="secondary" disabled={busy}
          onClick={() => run(async () => setSelected(await api('assets/' + asset.id)))}>{asset.title}</button></li>)}</ul>
      </section>
      {selected && <section>
        <h2>{selected.title}</h2>
        <img src={'/api/assets/' + selected.id + '/file'} alt={selected.title} />
        <p><a href={'/api/assets/' + selected.id + '/file'} download>画像をダウンロード</a></p>
        {canEdit && <>
          <form key={selected.id} onSubmit={submit(async data => {
            setSelected(await api('assets/' + selected.id, json('PATCH', Object.fromEntries(data))));
            setAssets(await api('assets'));
          })}>
            <label>編集タイトル<input name="title" defaultValue={selected.title} maxLength={150} required /></label>
            <button disabled={busy}>更新</button>
          </form>
          <button className="secondary" disabled={busy} onClick={() => run(async () => {
            if (!window.confirm('この資料を削除しますか？')) return;
            await api('assets/' + selected.id, {method: 'DELETE'});
            setSelected(null);
            setAssets(await api('assets'));
          })}>削除</button>
        </>}
      </section>}
      {canEdit && <section>
        <h2>資料登録</h2>
        <form onSubmit={submit(async (data, form) => {
          await api('assets', {method: 'POST', body: data});
          form.reset();
          setAssets(await api('assets'));
        })}>
          <label>新規タイトル<input name="title" maxLength={150} required /></label>
          <label>画像<input name="file" type="file" accept="image/png,image/jpeg" required /></label>
          <button disabled={busy}>資料を登録</button>
        </form>
      </section>}
      {user.role === 'Admin' && <section>
        <h2>企業内の管理</h2>
        <button disabled={busy} onClick={() => run(async () => setUsers(await api('users')))}>ユーザー一覧</button>
        <button className="secondary" disabled={busy} onClick={() => run(async () => setEvents(await api('audit-events')))}>監査ログ</button>
        {users && <ul>{users.map(person => <li key={person.id}>
          {person.username} · {person.role}
          {person.id !== user.id && <form onSubmit={submit(async data => {
            await api('users/' + person.id + '/role', json('PATCH', Object.fromEntries(data)));
            setUsers(await api('users'));
          })}>
            <label>ロール<select name="role" defaultValue={person.role}>
              <option>Viewer</option><option>Editor</option><option>Admin</option>
            </select></label><button disabled={busy}>ロールを変更</button>
          </form>}
        </li>)}</ul>}
        {events && <ul>{events.map(event => <li key={event.id}>
          {new Date(event.occurred_at).toLocaleString('ja-JP')} · {event.operation} · {event.outcome}
          <br /><small>主体 {event.actor}{event.target && ' · 対象 ' + event.target}</small>
        </li>)}</ul>}
      </section>}
    </>}
  </main>;
}
