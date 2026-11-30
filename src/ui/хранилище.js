/* Хранилище состояния: IndexedDB, при недоступности — localStorage.
   Одна запись: ключ «состояние». */
(function (корень) {
  'use strict';

  var БАЗА = 'учёба-английский';
  var ХРАНИЛИЩЕ = 'данные';
  var КЛЮЧ = 'состояние';

  function открыть() {
    return new Promise(function (готово, отказ) {
      if (typeof indexedDB === 'undefined') return отказ(new Error('нет IndexedDB'));
      var запрос = indexedDB.open(БАЗА, 1);
      запрос.onupgradeneeded = function () {
        запрос.result.createObjectStore(ХРАНИЛИЩЕ);
      };
      запрос.onsuccess = function () { готово(запрос.result); };
      запрос.onerror = function () { отказ(запрос.error || new Error('база не открылась')); };
    });
  }

  function изЛокальногоХранилища() {
    try {
      var сырое = localStorage.getItem(БАЗА);
      return сырое ? JSON.parse(сырое) : null;
    } catch (ошибка) {
      return null;
    }
  }

  function прочитать() {
    return открыть().then(function (база) {
      return new Promise(function (готово, отказ) {
        var сделка = база.transaction(ХРАНИЛИЩЕ, 'readonly');
        var запрос = сделка.objectStore(ХРАНИЛИЩЕ).get(КЛЮЧ);
        запрос.onsuccess = function () { готово(запрос.result || null); };
        запрос.onerror = function () { отказ(запрос.error); };
      });
    }).then(function (избазы) {
      /* IndexedDB могла открыться пустой после сбоя — тогда подхватываем откатную копию. */
      return избазы || изЛокальногоХранилища();
    }).catch(изЛокальногоХранилища);
  }

  function записать(состояние) {
    var текст = '';
    try { текст = JSON.stringify(состояние); } catch (ошибка) { текст = ''; }
    return открыть().then(function (база) {
      return new Promise(function (готово, отказ) {
        var сделка = база.transaction(ХРАНИЛИЩЕ, 'readwrite');
        сделка.objectStore(ХРАНИЛИЩЕ).put(состояние, КЛЮЧ);
        сделка.oncomplete = function () { готово(true); };
        сделка.onerror = function () { отказ(сделка.error); };
      });
    }).catch(function () {
      try {
        localStorage.setItem(БАЗА, текст);
        return true;
      } catch (ошибка) {
        return false;
      }
    });
  }

  function стереть() {
    return открыть().then(function (база) {
      return new Promise(function (готово) {
        var сделка = база.transaction(ХРАНИЛИЩЕ, 'readwrite');
        сделка.objectStore(ХРАНИЛИЩЕ).delete(КЛЮЧ);
        сделка.oncomplete = function () { готово(true); };
        сделка.onerror = function () { готово(false); };
      });
    }).catch(function () {
      try {
        localStorage.removeItem(БАЗА);
        return true;
      } catch (ошибка) {
        return false;
      }
    });
  }

  /* Просим браузер не вытеснять данные — защита от чистки Safari. */
  function попроситьПостоянство() {
    if (navigator.storage && navigator.storage.persist) {
      return navigator.storage.persist().catch(function () { return false; });
    }
    return Promise.resolve(false);
  }

  function занято() {
    if (navigator.storage && navigator.storage.estimate) {
      return navigator.storage.estimate().then(function (оценка) {
        return оценка.usage || 0;
      }).catch(function () { return 0; });
    }
    return Promise.resolve(0);
  }

  корень.Хранилище = {
    прочитать: прочитать,
    записать: записать,
    стереть: стереть,
    попроситьПостоянство: попроситьПостоянство,
    занято: занято
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
