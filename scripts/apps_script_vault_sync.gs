/**
 * qt-8m4k9x 6年真实行情数据库（market-data-6y-vault）每日增量自动镜像至 Google 云盘
 * 用法（一次性配置，只需 1 分钟）：
 *   1. 打开 https://script.google.com/ 新建项目（或直接粘贴进你现有的 V9.0 同步脚本里）。
 *   2. 保存后，在编辑器顶部下拉框选中 `installVaultDailyTriggers` 点一次「运行」并授权 Google Drive 权限。
 *   3. 之后每天北京时间 16:30 / 19:30 / 21:00 自动对比 GitHub Release 的 updated_at & size，
 *      只把当天发生变化的 .parquet 分片（最大 25.4 MB，兼容 Apps Script 50 MB 上限）覆写进 `06_6年真实行情数据库`。
 */

const VAULT_REPO = "zgdlg123-hub/qt-8m4k9x";
const VAULT_TAG = "market-data-6y-vault";
const VAULT_DRIVE_FOLDER = "06_6年真实行情数据库";
const VAULT_SYNC_PROP_KEY = "DWL_VAULT_ASSET_META_V1";
const VAULT_MAX_FILES_PER_RUN = 12; // 避免单次触发超过 Apps Script 6 分钟上限

function _getOrCreateFolder_(folderName) {
  const it = DriveApp.getFoldersByName(folderName);
  if (it.hasNext()) return it.next();
  return DriveApp.createFolder(folderName);
}

function _upsertDriveFile_(folder, name, blob) {
  const existing = folder.getFilesByName(name);
  if (existing.hasNext()) {
    const f = existing.next();
    // 删除旧同名文件再建新文件，保证云盘只留唯一最新份且兼容 DriveApp 无覆盖写接口
    f.setTrashed(true);
    while (existing.hasNext()) {
      existing.next().setTrashed(true);
    }
  }
  return folder.createFile(blob.setName(name));
}

function syncVaultFromGitHubRelease() {
  const startMs = Date.now();
  const folder = _getOrCreateFolder_(VAULT_DRIVE_FOLDER);
  const props = PropertiesService.getScriptProperties();
  let cache = {};
  try {
    cache = JSON.parse(props.getProperty(VAULT_SYNC_PROP_KEY) || "{}");
  } catch (e) {
    cache = {};
  }

  const apiUrl = "https://api.github.com/repos/" + VAULT_REPO + "/releases/tags/" + VAULT_TAG;
  const resp = UrlFetchApp.fetch(apiUrl, {
    method: "get",
    headers: { "User-Agent": "dwl-apps-script-vault-sync" },
    muteHttpExceptions: true,
  });
  if (resp.getResponseCode() !== 200) {
    Logger.log("GitHub Release API 失败: HTTP " + resp.getResponseCode());
    return;
  }

  const rel = JSON.parse(resp.getContentText());
  const assets = rel.assets || [];
  let updated = 0;
  let skipped = 0;

  // 优先同步 manifest_meta.json 与最新年份分片
  assets.sort(function (a, b) {
    const pa = a.name === "manifest_meta.json" ? 0 : (a.name.indexOf("2026") >= 0 ? 1 : 2);
    const pb = b.name === "manifest_meta.json" ? 0 : (b.name.indexOf("2026") >= 0 ? 1 : 2);
    return pa - pb;
  });

  for (let i = 0; i < assets.length; i++) {
    const a = assets[i];
    const name = String(a.name || "");
    const size = Number(a.size || 0);
    if (!name || size > 48 * 1024 * 1024) {
      skipped++;
      continue;
    }
    const stamp = String(a.updated_at || "") + "|" + String(size);
    if (cache[name] === stamp) {
      skipped++;
      continue;
    }
    if (updated >= VAULT_MAX_FILES_PER_RUN || (Date.now() - startMs) > 260000) {
      Logger.log("本轮达到单次限额，剩余变动分片将在下一触发窗口自动续传。");
      break;
    }
    const dl = UrlFetchApp.fetch(a.browser_download_url, {
      method: "get",
      followRedirects: true,
      headers: { "User-Agent": "dwl-apps-script-vault-sync" },
      muteHttpExceptions: true,
    });
    if (dl.getResponseCode() === 200) {
      _upsertDriveFile_(folder, name, dl.getBlob());
      cache[name] = stamp;
      updated++;
      Logger.log("已同步: " + name + " (" + (size / 1048576).toFixed(2) + " MB)");
    } else {
      Logger.log("下载失败: " + name + " HTTP " + dl.getResponseCode());
    }
  }

  props.setProperty(VAULT_SYNC_PROP_KEY, JSON.stringify(cache));
  Logger.log("Vault 镜像完成 | 更新=" + updated + " | 跳过未变=" + skipped);
}

/**
 * 一次性安装每天北京时间 16:30 / 19:30 / 21:00 三个自动镜像触发器
 */
function installVaultDailyTriggers() {
  const fnName = "syncVaultFromGitHubRelease";
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === fnName) ScriptApp.deleteTrigger(t);
  });
  [16, 19, 21].forEach(function (hour) {
    ScriptApp.newTrigger(fnName)
      .timeBased()
      .everyDays(1)
      .atHour(hour)
      .nearMinute(30)
      .create();
  });
  Logger.log("已安装每日 16:30 / 19:30 / 21:30 自动镜像触发器（按脚本时区 Asia/Shanghai）。");
}
