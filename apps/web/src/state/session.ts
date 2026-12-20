const PROJECT_KEY = "xfmusic_project";

export function getProjectId(): number | null {
  const v = localStorage.getItem(PROJECT_KEY);
  return v ? Number(v) : null;
}

export function setProjectId(id: number | null) {
  if (id == null) localStorage.removeItem(PROJECT_KEY);
  else localStorage.setItem(PROJECT_KEY, String(id));
}
