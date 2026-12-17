// Public and local replay pages use exactly the same data shape. An offline
// file carries its own JSON, with no API calls, localhost server or credentials.
const embedded = document.getElementById('course-replays');
export const fileEdition = embedded !== null;
const offlineData = fileEdition ? JSON.parse(embedded.textContent) : null;
export function saveLocation(url) {
  if (!fileEdition) history.replaceState(null, '', url);
}
export function quadcopterUrl() {
  return offlineData?.quadcopter ?? './quadcopter.png';
}
export function reliefUrl() {
  return offlineData?.relief ?? './replays/yushan-relief.png';
}
export async function readReplay(name) {
  if (fileEdition) {
    if (!Object.hasOwn(offlineData, name)) throw new Error('此離線包缺少回放資料');
    return structuredClone(offlineData[name]);
  }
  const response = await fetch('./replays/' + name);
  if (!response.ok) throw new Error('回放載入失敗');
  return response.json();
}
