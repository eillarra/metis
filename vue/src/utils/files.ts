import { useI18n } from 'vue-i18n';

function get_internship_auto_files(education?: EducationTiny, internship?: Internship, role?: string): AutoFile[] {
  if (!education || !internship) {
    return [];
  }

  const { locale } = useI18n();
  const files: AutoFile[] = [];

  files.push({
    url: `/files/i/${internship.uuid}_logboek.pdf`,
    description: 'Logboek',
    tags: [`_visible:student`],
  });

  const timesheets_config: TimesheetsConfig | null =
    education.configuration.timesheets.find((timesheet) => {
      return timesheet.discipline_id == internship.discipline || timesheet.discipline_id === null;
    }) || null;

  if (timesheets_config && timesheets_config.template) {
    if (role && (role == '__all__' || timesheets_config.visible.includes(role))) {
      files.push({
        url: `/files/i/${internship.uuid}_${timesheets_config.code}.pdf`,
        description: timesheets_config.title[locale.value as 'en' | 'nl'] || 'Logboek (extra)',
        tags: timesheets_config.visible.map((r) => `_visible:${r}`),
      });
    }
  }

  return files;
}

export { get_internship_auto_files };
