import { newGameState } from '../../src/core/State';
import { describe, expect, it, vi } from 'vitest';
import { EventBus } from '../../src/core/EventBus';
import { angleDelta } from '../../src/core/Vec3';
import { readStick } from '../../src/input/stick';
import { InteractionSystem } from '../../src/world/InteractionSystem';
import { parseManifest } from '../../src/world/LocationManifest';

const state = newGameState('test', 1);

function setup() {
  const bus = new EventBus();
  const system = new InteractionSystem();
  system.init(state, bus);
  bus.emit('interactable:added', { id: 'door', position: { x: 0, y: 0, z: 1.5 }, prompt: 'Open door' });
  return { bus, system };
}

describe('EventBus', () => {
  it('stops delivering after unsubscribe', () => {
    const bus = new EventBus();
    const handler = vi.fn();
    const off = bus.on('interact:used', handler);
    bus.emit('interact:used', { id: 'a' });
    off();
    bus.emit('interact:used', { id: 'b' });
    expect(handler).toHaveBeenCalledTimes(1);
  });
});

describe('InteractionSystem', () => {
  it('focuses an interactable the player is near and facing, once', () => {
    const { bus, system } = setup();
    const focus = vi.fn();
    bus.on('interact:focus', focus);
    bus.emit('player:moved', { position: { x: 0, y: 0, z: 0 }, heading: 0 });
    system.update();
    system.update();
    expect(focus).toHaveBeenCalledTimes(1);
    expect(focus).toHaveBeenCalledWith(expect.objectContaining({ id: 'door', prompt: 'Open door' }));
  });

  it('ignores it from too far away or when facing away', () => {
    const { bus, system } = setup();
    const focus = vi.fn();
    bus.on('interact:focus', focus);
    bus.emit('player:moved', { position: { x: 0, y: 0, z: -5 }, heading: 0 });
    system.update();
    bus.emit('player:moved', { position: { x: 0, y: 0, z: 0 }, heading: Math.PI });
    system.update();
    expect(focus).not.toHaveBeenCalled();
  });

  it('turns the interact input into interact:used only with something in focus', () => {
    const { bus, system } = setup();
    const used = vi.fn();
    bus.on('interact:used', used);
    bus.emit('input:interact', {});
    expect(used).not.toHaveBeenCalled();
    bus.emit('player:moved', { position: { x: 0, y: 0, z: 0 }, heading: 0 });
    system.update();
    bus.emit('input:interact', {});
    expect(used).toHaveBeenCalledWith({ id: 'door' });
  });

  it('updates the focus when the prompt changes', () => {
    const { bus, system } = setup();
    bus.emit('player:moved', { position: { x: 0, y: 0, z: 0 }, heading: 0 });
    system.update();
    const focus = vi.fn();
    bus.on('interact:focus', focus);
    bus.emit('interactable:added', { id: 'door', position: { x: 0, y: 0, z: 1.5 }, prompt: 'Close door' });
    system.update();
    expect(focus).toHaveBeenCalledWith(expect.objectContaining({ id: 'door', prompt: 'Close door' }));
  });

  it('puts the offers in one place in one box, and asks which when used', () => {
    const { bus, system } = setup();
    bus.emit('interactable:added', { id: 'talk', position: { x: 3, y: 0, z: 1.5 }, prompt: 'Talk', group: 'Tobias' });
    bus.emit('interactable:added', { id: 'work', position: { x: 3, y: 0, z: 1.5 }, prompt: 'Ask for work', group: 'Tobias' });
    const focus = vi.fn();
    const offer = vi.fn();
    const used = vi.fn();
    bus.on('interact:focus', focus);
    bus.on('interact:offer', offer);
    bus.on('interact:used', used);
    bus.emit('player:moved', { position: { x: 3, y: 0, z: 0 }, heading: 0 });
    system.update();
    expect(focus).toHaveBeenLastCalledWith(expect.objectContaining({ group: 'Tobias', options: [{ id: 'talk', prompt: 'Talk' }, { id: 'work', prompt: 'Ask for work' }] }));
    bus.emit('input:interact', {});
    expect(offer).toHaveBeenCalledWith({ title: 'Tobias', options: [{ id: 'talk', prompt: 'Talk' }, { id: 'work', prompt: 'Ask for work' }] });
    expect(used).not.toHaveBeenCalled();
  });

  it('stops listening after dispose', () => {
    const { bus, system } = setup();
    system.dispose();
    const used = vi.fn();
    bus.on('interact:used', used);
    bus.emit('input:interact', {});
    expect(used).not.toHaveBeenCalled();
  });
});

describe('readStick', () => {
  const read = (dx: number, dy: number) => readStick(dx, dy, 60, 0.15);

  it('reads zero inside the dead zone', () => {
    expect(read(5, 0).magnitude).toBe(0);
  });

  it('reads full deflection at and past the rim', () => {
    expect(read(0, -60).y).toBeCloseTo(1);
    expect(read(0, -400).magnitude).toBeCloseTo(1);
  });

  it('rescales so movement starts from zero at the dead zone edge', () => {
    expect(read(9.6, 0).magnitude).toBeLessThan(0.02);
  });
});

describe('angleDelta', () => {
  it('takes the short way round', () => {
    expect(angleDelta(0.1, Math.PI * 2 - 0.1)).toBeCloseTo(-0.2);
    expect(angleDelta(Math.PI * 2 - 0.1, 0.1)).toBeCloseTo(0.2);
  });
});

describe('parseManifest', () => {
  const manifest = { location: 'x', version: '0.1.0', sizeBytes: 0, assets: { models: [], textures: [], audio: [] }, shared: [] };

  it('accepts a valid manifest', () => {
    expect(parseManifest(manifest, 'x').location).toBe('x');
  });

  it('rejects a malformed manifest or the wrong location', () => {
    expect(() => parseManifest({ location: 'x' }, 'x')).toThrow();
    expect(() => parseManifest(manifest, 'y')).toThrow();
  });
});
