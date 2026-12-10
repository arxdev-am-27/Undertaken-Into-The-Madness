/** The HUD's art lives in `public/ui`, cut from the owner's sheets by `art/tools/cut_ui.py` in the art repo. */
export const iconUrl = (name: string): string => `url(${import.meta.env.BASE_URL}ui/${name}.png)`;
