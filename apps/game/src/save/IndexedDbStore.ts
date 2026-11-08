import type { SaveStore } from './SaveStore';

const DATABASE = 'undertaken';
const STORE = 'saves';

const done = <T>(request: IDBRequest<T>): Promise<T> =>
  new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error('IndexedDB request failed'));
  });

export class IndexedDbStore implements SaveStore {
  private readonly database: Promise<IDBDatabase>;

  constructor() {
    const open = indexedDB.open(DATABASE, 1);
    open.onupgradeneeded = () => open.result.createObjectStore(STORE);
    this.database = done(open);
  }

  private async store(mode: IDBTransactionMode): Promise<IDBObjectStore> {
    return (await this.database).transaction(STORE, mode).objectStore(STORE);
  }

  async get(key: string): Promise<string | null> {
    return ((await done((await this.store('readonly')).get(key))) as string | undefined) ?? null;
  }

  async put(key: string, value: string): Promise<void> {
    await done((await this.store('readwrite')).put(value, key));
  }

  async remove(key: string): Promise<void> {
    await done((await this.store('readwrite')).delete(key));
  }

  async keys(): Promise<string[]> {
    return (await done((await this.store('readonly')).getAllKeys())).map(String);
  }
}
