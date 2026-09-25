import { createI18n } from 'vue-i18n';

import messages from './locales';

export type MessageLanguages = keyof typeof messages;
export type MessageSchema = (typeof messages)['en'];

/* eslint-disable @typescript-eslint/no-empty-object-type -- https://vue-i18n.intlify.dev/guide/advanced/typescript.html#global-resource-schema-type-definition */
declare module 'vue-i18n' {
  export interface DefineLocaleMessage extends MessageSchema {}
  export interface DefineDateTimeFormat {}
  export interface DefineNumberFormat {}
}
/* eslint-enable @typescript-eslint/no-empty-object-type */

export { createI18n, messages };
