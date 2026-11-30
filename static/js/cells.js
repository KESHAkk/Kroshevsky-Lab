// Одно поколение игры «Жизнь» на поле со склеенными краями. Общая часть для превью на карточках и страницы 404.
export function lifeStep(cells, cols, rows) {
  const next = new Uint8Array(cols * rows);
  for (let y = 0; y < rows; y++) {
    for (let x = 0; x < cols; x++) {
      let n = 0;
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        if (dx || dy) n += cells[(y + dy + rows) % rows * cols + (x + dx + cols) % cols];
      }
      next[y * cols + x] = n === 3 || (n === 2 && cells[y * cols + x]) ? 1 : 0;
    }
  }
  return next;
}
