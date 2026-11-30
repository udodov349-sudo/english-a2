/* Офлайн-оболочка: service worker обязан пережить сервер, который запрещает кэш.
   Проверяем собранный sw.js в песочнице: настоящий браузер для этого не нужен. */
'use strict';

const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { создатьРаннер } = require('./раннер.js');

const { проверить, равно, итог } = создатьРаннер('офлайн.test.js');

const ПУТЬ = path.join(__dirname, '..', 'сборка', 'Тренажёр', 'sw.js');

if (!fs.existsSync(ПУТЬ)) {
  console.log('  ПРОВАЛ сборка не найдена: сначала python build.py');
  process.exitCode = 1;
  итог();
  return;
}

const КОД = fs.readFileSync(ПУТЬ, 'utf8');

function ответ(метка) {
  const объект = { ok: true, status: 200, type: 'basic', метка: метка };
  объект.clone = () => объект;
  объект.text = () => метка;
  return объект;
}

function адрес(запрос) {
  const сырой = typeof запрос === 'string' ? запрос : (запрос && запрос.url) || '';
  const безДомена = сырой.replace(/^https?:\/\/[^/]+/, '');
  const нормальный = безДомена.replace(/^\//, './');
  return нормальный === '' ? './' : нормальный;
}

function окружение(параметры) {
  const п = параметры || {};
  const сбойные = п.сбойные || [];
  const хранилище = new Map();
  const обработчики = {};

  const кэш = {
    add: async (файл) => {
      if (сбойные.indexOf(файл) !== -1) throw new Error('Cache-Control: no-store');
      хранилище.set(адрес(файл), ответ(файл));
    },
    put: async (запрос, отв) => { хранилище.set(адрес(запрос), отв); },
    keys: async () => Array.from(хранилище.keys())
  };

  const caches = {
    open: async () => кэш,
    keys: async () => ['английский-тест'],
    delete: async () => true,
    match: async (запрос) => хранилище.get(адрес(запрос))
  };

  const self = {
    addEventListener: (тип, фн) => { обработчики[тип] = фн; },
    skipWaiting: async () => true,
    clients: { claim: async () => true }
  };

  vm.runInNewContext(КОД, {
    self,
    caches,
    fetch: () => Promise.reject(new Error('нет сети')),
    Response: { error: () => ({ нетОтвета: true }) },
    Promise,
    console,
    URL
  });

  return { обработчики, хранилище };
}

function установить(обработчики) {
  let дело = null;
  обработчики.install({ waitUntil: (обещание) => { дело = обещание; } });
  return дело;
}

function запросить(обработчики, путь, режим) {
  let дело = null;
  обработчики.fetch({
    request: { method: 'GET', mode: режим || 'navigate', url: 'http://местный' + путь },
    respondWith: (обещание) => { дело = обещание; }
  });
  return дело;
}

(async () => {
  /* 1. Обычный сервер: в кэш попадают все файлы оболочки */
  const обычный = окружение({});
  await установить(обычный.обработчики);
  равно('в кэше четыре файла оболочки', обычный.хранилище.size, 4);
  проверить('index.html в кэше', обычный.хранилище.has('./index.html'));

  /* 2. Сервер с no-store на один файл: установка не падает, остальное кэшируется */
  const строгий = окружение({ сбойные: ['./index.html'] });
  await установить(строгий.обработчики);
  равно('при отказе одного файла остальные на месте', строгий.хранилище.size, 3);
  проверить('установка не прервалась целиком', строгий.хранилище.has('./'));

  /* 3. Без сети переход отдаёт index.html из кэша */
  const переход = await запросить(обычный.обработчики, '/новая-страница', 'navigate');
  равно('офлайн-переход отдал оболочку', переход && переход.text && переход.text(), './index.html');

  /* 4. Пустой кэш без сети: не исключение, а понятный отказ */
  const пустой = окружение({ сбойные: ['./', './index.html', './manifest.json', './icon.svg'] });
  await установить(пустой.обработчики);
  let беда = null;
  let отказ = null;
  try {
    отказ = await запросить(пустой.обработчики, '/', 'navigate');
  } catch (ошибка) {
    беда = ошибка;
  }
  проверить('пустой кэш не бросает исключение', беда === null);
  проверить('пустой кэш отдаёт отказ, а не пустоту', Boolean(отказ));

  итог();
})();
