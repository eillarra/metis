<style lang="scss">
.metis__md-editor {
  .toastui-editor-defaultUI {
    border-radius: 0;
    border: 0px;
  }

  .toastui-editor-defaultUI-toolbar {
    padding: 0 !important;
  }

  .ProseMirror {
    height: 100%;
    background-color: #f7f9fc;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 14px;
  }

  .toastui-editor-tabs,
  .toastui-editor-contents {
    font-family: 'UGent Panno SemiLight', 'Arial', sans-serif;
    font-size: 18px !important;
    line-height: 1.4;
    padding-left: 0 !important;
    padding-right: 0 !important;
  }

  .toastui-editor-contents :not(table) {
    line-height: inherit;
  }

  .toastui-editor-contents ul > li::before,
  .toastui-editor-contents ol > li::before {
    color: inherit;
  }

  .toastui-editor-contents ul > li::before {
    margin-top: 10px;
    background-color: #222;
  }

  .toastui-editor-tabs .tab-item {
    font-size: 16px !important;
  }

  .mustache-tag,
  .mustache-logic-tag {
    color: inherit;
    font-family: 'Roboto Mono', monospace;
    font-size: 0.8rem;
  }

  .mustache-tag {
    background-color: #fcf8e3;
  }

  .mustache-logic-tag {
    background-color: #e9f0fa;
  }
}
</style>

<template>
  <div
    ref="canvas"
    class="metis__md-editor bg-white full-width"
    autocorrect="off"
    autocapitalize="off"
    spellcheck="false"
  />
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue';

import { EXTERNAL_LINK_ATTRIBUTES, openLinksInNewWindow } from '@/utils/markdown';

import '@toast-ui/editor/dist/toastui-editor.css';
import Editor from '@toast-ui/editor';

const emit = defineEmits(['update:modelValue']);

const props = defineProps<{
  modelValue: string | undefined;
}>();

const canvas = ref<HTMLElement | null>(null);
const options = {
  usageStatistics: false,
  height: 'auto',
  maxHeight: '350px',
  minWidth: '100%',
  language: 'en-US',
  useCommandShortcut: true,
  hideModeSwitch: true,
  initialEditType: 'markdown',
  previewStyle: 'vertical',
  previewHighlight: false,
  toolbarItems: [['bold', 'italic', 'link'], ['ul', 'ol'], ['quote']],
  // The preview pane sits in an editor dialog; links should not replace the application.
  linkAttributes: EXTERNAL_LINK_ATTRIBUTES,
  customHTMLRenderer: {
    text(node: any) {
      if (!node.literal) return;
      const text = node.literal;

      // Fast check: if no mustache tags, explicitly return text to ensure it renders
      if (text.indexOf('{{') === -1 && text.indexOf('{%') === -1) {
        return { type: 'text', content: text };
      }

      // Split by {{...}} or {%...%}
      // Use [^}]+/[^%]+ to match content, prevent greedy matching issues
      const parts = text.split(/({{[^}]+}}|{%[^%]+%})/g);
      const result: any[] = [];

      parts.forEach((part: string) => {
        if (!part) return;

        const isVariable = part.startsWith('{{') && part.endsWith('}}');
        const isLogic = part.startsWith('{%') && part.endsWith('%}');

        if (isVariable || isLogic) {
          result.push({
            type: 'openTag',
            tagName: 'code',
            classNames: [isLogic ? 'mustache-logic-tag' : 'mustache-tag'],
          });
          result.push({
            type: 'text',
            content: part,
          });
          result.push({
            type: 'closeTag',
            tagName: 'code',
          });
        } else {
          result.push({
            type: 'text',
            content: part,
          });
        }
      });

      return result;
    },
    htmlInline(node: { literal: string }) {
      return { type: 'html' as const, content: openLinksInNewWindow(node.literal) };
    },
    htmlBlock(node: { literal: string }) {
      return [
        { type: 'openTag' as const, tagName: 'div', outerNewLine: true },
        { type: 'html' as const, content: openLinksInNewWindow(node.literal) },
        { type: 'closeTag' as const, tagName: 'div', outerNewLine: true },
      ];
    },
  },
};

onMounted(() => {
  const editor = new Editor({
    el: canvas.value,
    initialValue: props.modelValue,
    ...options,
  });

  editor.on('change', () => {
    emit('update:modelValue', editor.getMarkdown());
  });
});
</script>
