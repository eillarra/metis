import { useI18n } from 'vue-i18n';

function get_internship_auto_files(education?: EducationTiny, internship?: Internship, role?: string): AutoFile[] {
  if (!education || !internship) {
    return [];
  }

  const { locale } = useI18n();
  const files: AutoFile[] = [];

  // Generated PDFs come from the education's `generated_document_types` config.
  // Each entry has a code, title (Translation), and optional template override.
  // The URL pattern is `/files/i/{uuid}_{code}.pdf`.
  const generatedTypes: GeneratedDocumentTypeConfig[] = education.configuration?.generated_document_types || [];

  for (const docType of generatedTypes) {
    files.push({
      url: `/files/i/${internship.uuid}_${docType.code}.pdf`,
      description: docType.title[locale.value as 'en' | 'nl'] || docType.title.en || docType.code,
      tags: [`_visible:student`],
    });
  }

  return files;
}

export { get_internship_auto_files };
