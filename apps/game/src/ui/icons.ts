/** The HUD's art lives in `public/ui`, cut from the owner's sheets by `art/tools/cut_ui.py`. */
export const iconUrl = (name: string): string => `url(${import.meta.env.BASE_URL}ui/${name}.png)`;
