'use strict';

const githubLink = '<li class="toctree l1"><a class="reference external" href="https://github.com/jab/bidict">GitHub Repository</a></li>';

document.addEventListener('DOMContentLoaded', () => {
  document.querySelector('.sidebar-tree > ul').insertAdjacentHTML('beforeend', githubLink);
});

const headElements = [
  ['link', {rel: 'apple-touch-icon', sizes: '180x180', href: '/_static/apple-touch-icon.png'}],
  ['link', {rel: 'icon', type: 'image/png', sizes: '32x32', href: '/_static/favicon-32x32.png'}],
  ['link', {rel: 'icon', type: 'image/png', sizes: '16x16', href: '/_static/favicon-16x16.png'}],
  ['link', {rel: 'manifest', href: '/_static/site.webmanifest'}],
  ['link', {rel: 'mask-icon', href: '/_static/safari-pinned-tab.svg', color: '#5bbad5'}],
  ['meta', {name: 'msapplication-TileColor', content: '#da532c'}],
  ['meta', {name: 'theme-color', content: '#ffffff'}],
];

for (const [tag, attributes] of headElements) {
  const element = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    element.setAttribute(name, value);
  }
  document.head.append(element);
}
