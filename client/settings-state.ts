export function settingsPatchBody(form: Pick<FormData, "get">): { theme: string; reduced_motion: boolean; low_data_mode: boolean } {
  return {
    theme: String(form.get("theme")),
    reduced_motion: form.get("reduced_motion") === "on",
    low_data_mode: form.get("low_data_mode") === "on",
  };
}
