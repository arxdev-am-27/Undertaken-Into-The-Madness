import { Directory, Encoding, Filesystem } from '@capacitor/filesystem';
import type { SaveStore } from './SaveStore';

const FOLDER = 'saves';
const file = (key: string) => `${FOLDER}/${encodeURIComponent(key)}.json`;

/** App storage on Android, which survives WebView data clears and app updates. */
export class CapacitorStore implements SaveStore {
  async get(key: string): Promise<string | null> {
    // Looking first, because the plugin logs an error for every missing file.
    if (!(await this.keys()).includes(key)) return null;
    const { data } = await Filesystem.readFile({ path: file(key), directory: Directory.Data, encoding: Encoding.UTF8 });
    return data as string;
  }

  async put(key: string, value: string): Promise<void> {
    await Filesystem.writeFile({ path: file(key), data: value, directory: Directory.Data, encoding: Encoding.UTF8, recursive: true });
  }

  async remove(key: string): Promise<void> {
    await Filesystem.deleteFile({ path: file(key), directory: Directory.Data }).catch(() => undefined);
  }

  async keys(): Promise<string[]> {
    // No folder yet just means no saves yet.
    const listing = await Filesystem.readdir({ path: FOLDER, directory: Directory.Data }).catch(() => ({ files: [] }));
    return listing.files.map(({ name }) => decodeURIComponent(name.replace(/\.json$/, '')));
  }
}

/** Puts a copy where a file manager can reach it, since an APK can't "download" one. Returns where it went. */
export async function exportToDocuments(text: string): Promise<string> {
  const path = `Undertaken/undertaken-save-${Date.now()}.json`;
  const { uri } = await Filesystem.writeFile({ path, data: text, directory: Directory.Documents, encoding: Encoding.UTF8, recursive: true });
  return uri;
}
