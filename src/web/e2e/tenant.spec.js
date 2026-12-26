const {test, expect} = require('@playwright/test');

test('企業Aの画像付き資料をAのViewerだけが閲覧できる', async ({browser}) => {
  const baseURL = process.env.LAB_URL || 'http://localhost:3300';
  const password = process.env.LAB_PASSWORD;
  const title = '画面検証 ' + Date.now();

  async function signIn(id) {
    const page = await browser.newPage({baseURL});
    await page.goto('/');
    await page.getByLabel('ユーザーID').fill(id);
    await page.getByLabel('パスワード').fill(password);
    await page.getByRole('button', {name: 'ログイン', exact: true}).click();
    await expect(page.getByRole('heading', {name: '資料一覧'})).toBeVisible();
    return page;
  }

  const editor = await signIn('a-editor');
  await editor.getByLabel('新規タイトル').fill(title);
  await editor.getByLabel('画像', {exact: true}).setInputFiles({
    name: 'sample.png',
    mimeType: 'image/png',
    buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGgAAACEAIHJde6SAAAAAElFTkSuQmCC', 'base64'),
  });
  await editor.getByRole('button', {name: '資料を登録'}).click();
  await expect(editor.getByRole('button', {name: title})).toBeVisible();

  try {
    const viewer = await signIn('a-viewer');
    await viewer.getByRole('button', {name: title}).click();
    await expect(viewer.getByRole('img', {name: title})).toHaveJSProperty('naturalWidth', 1);
    await expect(viewer.getByRole('button', {name: '更新', exact: true})).toHaveCount(0);
    const other = await signIn('b-admin');
    await expect(other.getByRole('button', {name: title})).toHaveCount(0);
  } finally {
    await editor.getByRole('button', {name: title}).click();
    editor.once('dialog', dialog => dialog.accept());
    await editor.getByRole('button', {name: '削除', exact: true}).click();
    await expect(editor.getByRole('button', {name: title})).toHaveCount(0);
  }
});
