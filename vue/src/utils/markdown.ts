import { marked } from 'marked';

function render(text: string) {
  return marked.parse(text);
};

export { render };
