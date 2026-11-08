import { z } from 'zod';

const manifestSchema = z.object({
  location: z.string().min(1),
  version: z.string().min(1),
  sizeBytes: z.number().int().nonnegative(),
  assets: z.object({
    models: z.array(z.string()),
    textures: z.array(z.string()),
    audio: z.array(z.string()),
  }),
  shared: z.array(z.string()),
});

export type LocationManifest = z.infer<typeof manifestSchema>;

export function parseManifest(data: unknown, expectedLocation: string): LocationManifest {
  const manifest = manifestSchema.parse(data);
  if (manifest.location !== expectedLocation) {
    throw new Error(`Manifest for "${manifest.location}" found where "${expectedLocation}" was expected`);
  }
  return manifest;
}
