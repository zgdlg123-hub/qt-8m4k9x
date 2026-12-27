/**
 * 选股器 AI 同步手册 · 自动同步（粘贴到你云盘现有的 Apps Script 项目里，作为一个新文件即可）
 * 作用：每小时把 GitHub 公开仓库里的 AGENTS.md 拉下来，覆盖到云盘文档《选股器_AI同步手册（最新）》。
 * 内容没变化就跳过，不会产生多余的修改记录。不需要任何 token（仓库是公开的）。
 *
 * 使用：粘贴保存后，在顶部函数下拉框选 setupAgentsDocSync ，点「运行」一次并授权，之后全自动。
 */

const AGENTS_DOC_ID = '1bQJlKr6aGKjUyumP02cKY-MWSfkgZy_yfUz0PQ7pp0o';
const AGENTS_RAW_URL = 'https://raw.githubusercontent.com/zgdlg123-hub/qt-8m4k9x/main/AGENTS.md';

/** 只需手动运行一次：建立每小时自动同步的定时器，并立刻同步一次 */
function setupAgentsDocSync() {
  ScriptApp.getProjectTriggers()
    .filter(t => t.getHandlerFunction() === 'syncAgentsDoc')
    .forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('syncAgentsDoc').timeBased().everyHours(1).create();
  syncAgentsDoc(true);
}

/** 定时器每小时调用；force=true 时无视缓存强制覆盖 */
function syncAgentsDoc(force) {
  const resp = UrlFetchApp.fetch(AGENTS_RAW_URL + '?t=' + Date.now(), { muteHttpExceptions: true });
  if (resp.getResponseCode() !== 200) {
    console.warn('AGENTS.md 拉取失败 HTTP ' + resp.getResponseCode());
    return;
  }
  const md = resp.getContentText('UTF-8');
  const hash = Utilities.base64Encode(
    Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, md, Utilities.Charset.UTF_8));
  const props = PropertiesService.getScriptProperties();
  if (force !== true && props.getProperty('AGENTS_DOC_HASH') === hash) {
    console.log('AGENTS.md 无变化，跳过');
    return;
  }

  DriveApp.getFileById(AGENTS_DOC_ID); // 确保已授权云盘权限
  let ok = false;
  try {
    // 首选：按 Markdown 导入，保留标题/表格/加粗格式
    const up = UrlFetchApp.fetch(
      'https://www.googleapis.com/upload/drive/v3/files/' + AGENTS_DOC_ID + '?uploadType=media',
      {
        method: 'patch',
        contentType: 'text/markdown; charset=UTF-8',
        payload: Utilities.newBlob(md, 'text/markdown').getBytes(),
        headers: { Authorization: 'Bearer ' + ScriptApp.getOAuthToken() },
        muteHttpExceptions: true
      });
    ok = up.getResponseCode() === 200;
    if (!ok) console.warn('Markdown 导入失败，改用纯文本：' + up.getContentText().slice(0, 200));
  } catch (e) {
    console.warn('Markdown 导入异常，改用纯文本：' + e);
  }
  if (!ok) {
    // 兜底：纯文本覆盖（格式简单，但内容完整，Gemini 一样能读）
    const body = DocumentApp.openById(AGENTS_DOC_ID).getBody();
    body.clear();
    body.setText(md);
  }
  props.setProperty('AGENTS_DOC_HASH', hash);
  console.log('✅ 已同步 AGENTS.md → 《选股器_AI同步手册（最新）》 ' + new Date());
}
