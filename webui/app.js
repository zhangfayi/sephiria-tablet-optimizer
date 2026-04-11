const state = {
  tablets: [],
  slotCount: 30,
  board: Array.from({ length: 5 }, () => Array(6).fill(null)),
  lastEvaluation: {
    cell_scores: Array.from({ length: 5 }, () => Array(6).fill(0)),
    placements: [],
  },
};

const tierLabelMap = {
  common: "普通",
  uncommon: "高级",
  rare: "稀有",
  legendary: "传说",
};

const searchInput = document.getElementById("searchInput");
const tierFilter = document.getElementById("tierFilter");
const tabletPool = document.getElementById("tabletPool");
const board = document.getElementById("board");
const boardWrap = document.querySelector(".board-wrap");
const scoreValue = document.getElementById("scoreValue");
const positiveValue = document.getElementById("positiveValue");
const rawValue = document.getElementById("rawValue");
const maxCellValue = document.getElementById("maxCellValue");
const coveredValue = document.getElementById("coveredValue");
const unlockValue = document.getElementById("unlockValue");
const zoomValue = document.getElementById("zoomValue");
const zoomInBtn = document.getElementById("zoomInBtn");
const zoomOutBtn = document.getElementById("zoomOutBtn");
const slotCountInput = document.getElementById("slotCountInput");
const maxCellInput = document.getElementById("maxCellInput");
const preferCappedInput = document.getElementById("preferCappedInput");
const preferGradientInput = document.getElementById("preferGradientInput");
const solveBtn = document.getElementById("solveBtn");
const stopBtn = document.getElementById("stopBtn");
const clearBtn = document.getElementById("clearBtn");
const solverStatus = document.getElementById("solverStatus");
const solverStatusTitle = document.getElementById("solverStatusTitle");
const solverStatusText = document.getElementById("solverStatusText");
const boardTitle = document.getElementById("boardTitle");
const targetFilterEnabled = document.getElementById("targetFilterEnabled");
const targetFilterPanel = document.getElementById("targetFilterPanel");
const targetFilterRows = document.getElementById("targetFilterRows");
const addTargetRuleBtn = document.getElementById("addTargetRuleBtn");
const cellTargetEnabled = document.getElementById("cellTargetEnabled");
const cellTargetPanel = document.getElementById("cellTargetPanel");
const cellTargetRows = document.getElementById("cellTargetRows");
const addCellTargetBtn = document.getElementById("addCellTargetBtn");
const rowTargetEnabled = document.getElementById("rowTargetEnabled");
const rowTargetPanel = document.getElementById("rowTargetPanel");
const rowTargetRows = document.getElementById("rowTargetRows");
const addRowTargetBtn = document.getElementById("addRowTargetBtn");
const tabletCardTemplate = document.getElementById("tabletCardTemplate");

let boardScale = 1;
let currentSolveController = null;
let currentSolveId = null;
let targetRuleId = 0;
let cellTargetId = 0;
let rowTargetId = 0;

function createTargetRule(score = "", count = "") {
  return { id: ++targetRuleId, score, count };
}

function createCellTarget(row = "", col = "", score = "") {
  return { id: ++cellTargetId, row, col, score };
}

function createRowTarget(row = "", score = "", count = "") {
  return { id: ++rowTargetId, row, score, count };
}

state.targetRules = [
  createTargetRule(5, 2),
  createTargetRule(4, 3),
  createTargetRule(3, 5),
];
state.cellTargets = [createCellTarget(1, 1, 3)];
state.rowTargets = [createRowTarget(1, 3, 2)];

function clampSlotCount(value) {
  const parsed = Number.parseInt(value, 10);
  if (!Number.isFinite(parsed)) return 30;
  return Math.max(18, Math.min(48, parsed));
}

function getMaxCellLimit() {
  const parsed = Number.parseInt(maxCellInput.value, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 5;
}

function getTargetRulesPayload() {
  return state.targetRules
    .map((rule) => ({
      score: Number.parseInt(rule.score, 10),
      count: Number.parseInt(rule.count, 10),
    }))
    .filter((rule) => Number.isFinite(rule.score) && rule.score > 0 && Number.isFinite(rule.count) && rule.count >= 0);
}

function getCellTargetsPayload() {
  return state.cellTargets
    .map((target) => ({
      row: Number.parseInt(target.row, 10) - 1,
      col: Number.parseInt(target.col, 10) - 1,
      score: Number.parseInt(target.score, 10),
    }))
    .filter(
      (target) =>
        Number.isFinite(target.row) &&
        target.row >= 0 &&
        Number.isFinite(target.col) &&
        target.col >= 0 &&
        Number.isFinite(target.score) &&
        target.score > 0
    );
}

function getRowTargetsPayload() {
  return state.rowTargets
    .map((target) => ({
      row: Number.parseInt(target.row, 10) - 1,
      score: Number.parseInt(target.score, 10),
      count: Number.parseInt(target.count, 10),
    }))
    .filter(
      (target) =>
        Number.isFinite(target.row) &&
        target.row >= 0 &&
        Number.isFinite(target.score) &&
        target.score > 0 &&
        Number.isFinite(target.count) &&
        target.count >= 0
    );
}

function isValidCell(row, col) {
  const rows = Math.ceil(state.slotCount / 6);
  return row >= 0 && row < rows && col >= 0 && col < 6 && row * 6 + col < state.slotCount;
}

function buildBoard(rows) {
  return Array.from({ length: rows }, () => Array(6).fill(null));
}

function normalizeBoardForSlotCount() {
  const rows = Math.ceil(state.slotCount / 6);
  const nextBoard = buildBoard(rows);
  for (let row = 0; row < rows; row += 1) {
    for (let col = 0; col < 6; col += 1) {
      if (isValidCell(row, col)) {
        nextBoard[row][col] = state.board[row]?.[col] || null;
      }
    }
  }
  state.board = nextBoard;
}

function syncExpandBagButton() {
  slotCountInput.value = String(state.slotCount);
  const rows = Math.ceil(state.slotCount / 6);
  if (state.slotCount === 30) {
    boardTitle.textContent = "5x6 起始背包";
  } else {
    boardTitle.textContent = `${rows} 行背包 · 当前 ${state.slotCount} 格`;
  }
}

function syncTargetFilterState() {
  targetFilterPanel.classList.toggle("is-disabled", !targetFilterEnabled.checked);
  cellTargetPanel.classList.toggle("is-disabled", !cellTargetEnabled.checked);
  rowTargetPanel.classList.toggle("is-disabled", !rowTargetEnabled.checked);
}

function getPlacedItems() {
  const placements = [];
  for (let row = 0; row < state.board.length; row += 1) {
    for (let col = 0; col < 6; col += 1) {
      if (!isValidCell(row, col)) continue;
      const cell = state.board[row][col];
      if (cell) {
        placements.push({
          name: cell.name,
          row,
          col,
          rotation: cell.rotation || 0,
        });
      }
    }
  }
  return placements;
}

function countPlacedItems() {
  const counts = {};
  getPlacedItems().forEach((item) => {
    counts[item.name] = (counts[item.name] || 0) + 1;
  });
  return counts;
}

async function fetchTablets() {
  const response = await fetch("/api/tablets");
  const data = await response.json();
  state.tablets = data.tablets;
}

function filteredTablets() {
  const query = searchInput.value.trim();
  const tier = tierFilter.value;
  return state.tablets.filter((tablet) => {
    const matchesTier = !tier || tablet.tier === tier;
    const matchesQuery = !query || tablet.name.includes(query);
    return matchesTier && matchesQuery;
  });
}

function renderTabletPool() {
  tabletPool.innerHTML = "";
  filteredTablets().forEach((tablet) => {
    const node = tabletCardTemplate.content.firstElementChild.cloneNode(true);
    node.dataset.name = tablet.name;
    node.querySelector("img").src = tablet.image_url;
    node.querySelector("img").alt = tablet.name;
    node.querySelector(".tablet-name").textContent = tablet.name;
    node.querySelector(".tablet-tier").textContent = `${tierLabelMap[tablet.tier] || tablet.tier}${tablet.constraint ? ` · ${tablet.constraint}` : ""}`;
    node.addEventListener("dragstart", (event) => {
      event.dataTransfer.setData("text/plain", JSON.stringify({ type: "pool", name: tablet.name }));
    });
    tabletPool.appendChild(node);
  });
}

function createBoardCell(row, col) {
  const cell = document.createElement("div");
  cell.className = "board-cell";
  cell.dataset.row = row;
  cell.dataset.col = col;

  if (!isValidCell(row, col)) {
    cell.classList.add("invalid");
    return cell;
  }

  cell.addEventListener("dragover", (event) => {
    event.preventDefault();
    cell.classList.add("over");
  });
  cell.addEventListener("dragleave", () => cell.classList.remove("over"));
  cell.addEventListener("drop", (event) => {
    event.preventDefault();
    cell.classList.remove("over");
    const data = JSON.parse(event.dataTransfer.getData("text/plain"));
    if (data.type === "pool") {
      placeTablet(data.name, row, col, 0);
    } else if (data.type === "board") {
      moveTablet(data.fromRow, data.fromCol, row, col);
    }
  });
  cell.addEventListener("contextmenu", (event) => {
    event.preventDefault();
    state.board[row][col] = null;
    renderBoard();
    updateEvaluation();
  });
  return cell;
}

function renderBoard() {
  board.innerHTML = "";
  for (let row = 0; row < state.board.length; row += 1) {
    for (let col = 0; col < 6; col += 1) {
      const cellElement = createBoardCell(row, col);
      if (isValidCell(row, col)) {
        const score = state.lastEvaluation.cell_scores?.[row]?.[col] ?? 0;
        const scoreEl = document.createElement("span");
        scoreEl.className = "board-cell-score";
        if (score > 0) scoreEl.classList.add("positive");
        else if (score < 0) scoreEl.classList.add("negative");
        else scoreEl.classList.add("zero");
        scoreEl.textContent = score > 0 ? `+${score}` : `${score}`;
        cellElement.appendChild(scoreEl);

        const piece = state.board[row][col];
        if (piece) {
          const pieceEl = document.createElement("div");
          pieceEl.className = "board-piece";
          pieceEl.draggable = true;
          pieceEl.addEventListener("dragstart", (event) => {
            event.dataTransfer.setData(
              "text/plain",
              JSON.stringify({ type: "board", fromRow: row, fromCol: col })
            );
          });
          pieceEl.addEventListener("click", () => {
            piece.rotation = (piece.rotation + 1) % (piece.turnable ? 4 : 1 || 1);
            renderBoard();
            updateEvaluation();
          });

          const img = document.createElement("img");
          img.src = piece.image_url;
          img.alt = piece.name;
          img.style.transform = `rotate(${piece.rotation * 90}deg)`;

          const label = document.createElement("span");
          label.className = "piece-label";
          label.textContent = piece.name;

          pieceEl.appendChild(img);
          pieceEl.appendChild(label);
          cellElement.appendChild(pieceEl);
        }
      }
      board.appendChild(cellElement);
    }
  }
}

function applyZoom() {
  boardScale = Math.max(0.7, Math.min(1.8, boardScale));
  document.documentElement.style.setProperty("--board-scale", String(boardScale));
  zoomValue.textContent = `${Math.round(boardScale * 100)}%`;
  boardWrap.scrollLeft = 0;
  boardWrap.scrollTop = 0;
}

function setSolving(isSolving) {
  solveBtn.disabled = isSolving;
  stopBtn.disabled = !isSolving;
  clearBtn.disabled = isSolving;
  slotCountInput.disabled = isSolving;
  maxCellInput.disabled = isSolving;
  preferCappedInput.disabled = isSolving;
  preferGradientInput.disabled = isSolving;
  targetFilterEnabled.disabled = isSolving;
  addTargetRuleBtn.disabled = isSolving;
  cellTargetEnabled.disabled = isSolving;
  addCellTargetBtn.disabled = isSolving;
  rowTargetEnabled.disabled = isSolving;
  addRowTargetBtn.disabled = isSolving;
  targetFilterRows.querySelectorAll("input, button").forEach((element) => {
    element.disabled = isSolving;
  });
  cellTargetRows.querySelectorAll("input, button").forEach((element) => {
    element.disabled = isSolving;
  });
  rowTargetRows.querySelectorAll("input, button").forEach((element) => {
    element.disabled = isSolving;
  });
  if (isSolving) {
    solverStatus.hidden = false;
  } else {
    solverStatus.hidden = true;
  }
}

function setSolverStatus(title, text) {
  solverStatusTitle.textContent = title;
  solverStatusText.textContent = text;
}

function getTieBreakMode() {
  if (preferCappedInput.checked) return "capped_cells";
  if (preferGradientInput.checked) return "high_distribution";
  return "default";
}

function enforceExclusiveToggles(changed) {
  if (changed === "capped" && preferCappedInput.checked) {
    preferGradientInput.checked = false;
  }
  if (changed === "gradient" && preferGradientInput.checked) {
    preferCappedInput.checked = false;
  }
}

function placeTablet(name, row, col, rotation = 0) {
  const tablet = state.tablets.find((item) => item.name === name);
  if (!tablet || !isValidCell(row, col)) return;
  state.board[row][col] = {
    name: tablet.name,
    image_url: tablet.image_url,
    turnable: tablet.turnable,
    rotation,
  };
  renderBoard();
  updateEvaluation();
}

function moveTablet(fromRow, fromCol, toRow, toCol) {
  const piece = state.board[fromRow][fromCol];
  if (!piece || !isValidCell(toRow, toCol)) return;
  state.board[fromRow][fromCol] = null;
  state.board[toRow][toCol] = piece;
  renderBoard();
  updateEvaluation();
}

function updateTargetRule(id, field, value) {
  const rule = state.targetRules.find((item) => item.id === id);
  if (!rule) return;
  rule[field] = value;
}

function removeTargetRule(id) {
  state.targetRules = state.targetRules.filter((rule) => rule.id !== id);
  if (!state.targetRules.length) {
    state.targetRules = [createTargetRule()];
  }
  renderTargetRules();
}

function addTargetRule() {
  state.targetRules.push(createTargetRule());
  renderTargetRules();
}

function updateCellTarget(id, field, value) {
  const target = state.cellTargets.find((item) => item.id === id);
  if (!target) return;
  target[field] = value;
}

function removeCellTarget(id) {
  state.cellTargets = state.cellTargets.filter((target) => target.id !== id);
  if (!state.cellTargets.length) {
    state.cellTargets = [createCellTarget()];
  }
  renderCellTargets();
}

function addCellTarget() {
  state.cellTargets.push(createCellTarget());
  renderCellTargets();
}

function updateRowTarget(id, field, value) {
  const target = state.rowTargets.find((item) => item.id === id);
  if (!target) return;
  target[field] = value;
}

function removeRowTarget(id) {
  state.rowTargets = state.rowTargets.filter((target) => target.id !== id);
  if (!state.rowTargets.length) {
    state.rowTargets = [createRowTarget()];
  }
  renderRowTargets();
}

function addRowTarget() {
  state.rowTargets.push(createRowTarget());
  renderRowTargets();
}

function renderTargetRules() {
  targetFilterRows.innerHTML = "";
  state.targetRules.forEach((rule) => {
    const row = document.createElement("div");
    row.className = "target-filter-row";

    const scoreLabel = document.createElement("label");
    const scoreText = document.createElement("span");
    scoreText.textContent = "分数";
    const scoreInput = document.createElement("input");
    scoreInput.type = "number";
    scoreInput.min = "1";
    scoreInput.value = rule.score;
    scoreInput.addEventListener("change", (event) => updateTargetRule(rule.id, "score", event.target.value));
    scoreLabel.appendChild(scoreText);
    scoreLabel.appendChild(scoreInput);

    const countLabel = document.createElement("label");
    const countText = document.createElement("span");
    countText.textContent = "格子数";
    const countInput = document.createElement("input");
    countInput.type = "number";
    countInput.min = "0";
    countInput.value = rule.count;
    countInput.addEventListener("change", (event) => updateTargetRule(rule.id, "count", event.target.value));
    countLabel.appendChild(countText);
    countLabel.appendChild(countInput);

    const removeBtn = document.createElement("button");
    removeBtn.className = "ghost compact";
    removeBtn.type = "button";
    removeBtn.textContent = "删除";
    removeBtn.addEventListener("click", () => removeTargetRule(rule.id));

    row.appendChild(scoreLabel);
    row.appendChild(countLabel);
    row.appendChild(removeBtn);
    targetFilterRows.appendChild(row);
  });
}

function renderCellTargets() {
  cellTargetRows.innerHTML = "";
  state.cellTargets.forEach((target) => {
    const row = document.createElement("div");
    row.className = "target-filter-row target-filter-row--cell";

    const rowLabel = document.createElement("label");
    const rowText = document.createElement("span");
    rowText.textContent = "行";
    const rowInput = document.createElement("input");
    rowInput.type = "number";
    rowInput.min = "1";
    rowInput.value = target.row;
    rowInput.addEventListener("change", (event) => updateCellTarget(target.id, "row", event.target.value));
    rowLabel.appendChild(rowText);
    rowLabel.appendChild(rowInput);

    const colLabel = document.createElement("label");
    const colText = document.createElement("span");
    colText.textContent = "列";
    const colInput = document.createElement("input");
    colInput.type = "number";
    colInput.min = "1";
    colInput.max = "6";
    colInput.value = target.col;
    colInput.addEventListener("change", (event) => updateCellTarget(target.id, "col", event.target.value));
    colLabel.appendChild(colText);
    colLabel.appendChild(colInput);

    const scoreLabel = document.createElement("label");
    const scoreText = document.createElement("span");
    scoreText.textContent = "目标级数";
    const scoreInput = document.createElement("input");
    scoreInput.type = "number";
    scoreInput.min = "1";
    scoreInput.value = target.score;
    scoreInput.addEventListener("change", (event) => updateCellTarget(target.id, "score", event.target.value));
    scoreLabel.appendChild(scoreText);
    scoreLabel.appendChild(scoreInput);

    const removeBtn = document.createElement("button");
    removeBtn.className = "ghost compact";
    removeBtn.type = "button";
    removeBtn.textContent = "删除";
    removeBtn.addEventListener("click", () => removeCellTarget(target.id));

    row.appendChild(rowLabel);
    row.appendChild(colLabel);
    row.appendChild(scoreLabel);
    row.appendChild(removeBtn);
    cellTargetRows.appendChild(row);
  });
}

function renderRowTargets() {
  rowTargetRows.innerHTML = "";
  state.rowTargets.forEach((target) => {
    const row = document.createElement("div");
    row.className = "target-filter-row target-filter-row--row";

    const rowLabel = document.createElement("label");
    const rowText = document.createElement("span");
    rowText.textContent = "行";
    const rowInput = document.createElement("input");
    rowInput.type = "number";
    rowInput.min = "1";
    rowInput.value = target.row;
    rowInput.addEventListener("change", (event) => updateRowTarget(target.id, "row", event.target.value));
    rowLabel.appendChild(rowText);
    rowLabel.appendChild(rowInput);

    const scoreLabel = document.createElement("label");
    const scoreText = document.createElement("span");
    scoreText.textContent = "级数";
    const scoreInput = document.createElement("input");
    scoreInput.type = "number";
    scoreInput.min = "1";
    scoreInput.value = target.score;
    scoreInput.addEventListener("change", (event) => updateRowTarget(target.id, "score", event.target.value));
    scoreLabel.appendChild(scoreText);
    scoreLabel.appendChild(scoreInput);

    const countLabel = document.createElement("label");
    const countText = document.createElement("span");
    countText.textContent = "数量";
    const countInput = document.createElement("input");
    countInput.type = "number";
    countInput.min = "0";
    countInput.value = target.count;
    countInput.addEventListener("change", (event) => updateRowTarget(target.id, "count", event.target.value));
    countLabel.appendChild(countText);
    countLabel.appendChild(countInput);

    const removeBtn = document.createElement("button");
    removeBtn.className = "ghost compact";
    removeBtn.type = "button";
    removeBtn.textContent = "删除";
    removeBtn.addEventListener("click", () => removeRowTarget(target.id));

    row.appendChild(rowLabel);
    row.appendChild(scoreLabel);
    row.appendChild(countLabel);
    row.appendChild(removeBtn);
    rowTargetRows.appendChild(row);
  });
}

async function updateEvaluation() {
  const placements = getPlacedItems();
  const response = await fetch("/api/evaluate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      placements,
      max_cell: getMaxCellLimit(),
      slot_count: state.slotCount,
    }),
  });
  const data = await response.json();
  state.lastEvaluation = data;
  scoreValue.textContent = data.score;
  positiveValue.textContent = data.positive_score;
  rawValue.textContent = data.raw_score;
  maxCellValue.textContent = data.max_cell_score;
  coveredValue.textContent = data.covered_bonus;
  unlockValue.textContent = data.unlock_count;
  renderBoard();
}

async function solveCurrentBoard() {
  const counts = countPlacedItems();
  currentSolveController = new AbortController();
  currentSolveId = `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  setSolverStatus("求解中", "正在搜索当前石板组合的更优摆法，请稍等。");
  setSolving(true);
  let shouldResetSolverStatus = true;
  try {
    const response = await fetch("/api/solve", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      signal: currentSolveController.signal,
      body: JSON.stringify({
        counts,
        max_cell: getMaxCellLimit(),
        tie_break: getTieBreakMode(),
        slot_count: state.slotCount,
        solve_id: currentSolveId,
        target_filter_enabled: targetFilterEnabled.checked,
        target_rules: getTargetRulesPayload(),
        cell_target_enabled: cellTargetEnabled.checked,
        cell_targets: getCellTargetsPayload(),
        row_target_enabled: rowTargetEnabled.checked,
        row_targets: getRowTargetsPayload(),
      }),
    });
    const data = await response.json();
    if (data.cancelled) {
      return;
    }
    if (data.timeout) {
      setSolverStatus("求解超时", data.message || "求解超过 3 分钟，已自动放弃。");
      shouldResetSolverStatus = false;
      return;
    }
    state.slotCount = data.slot_count || state.slotCount;
    syncExpandBagButton();
    state.board = buildBoard(Math.ceil(state.slotCount / 6));
    data.placements.forEach((placement) => {
      const tablet = state.tablets.find((item) => item.name === placement.name);
      state.board[placement.row][placement.col] = {
        name: placement.name,
        image_url: tablet?.image_url || placement.image_url,
        turnable: tablet?.turnable || false,
        rotation: placement.rotation,
      };
    });
    await updateEvaluation();
  } catch (error) {
    if (error.name !== "AbortError") {
      throw error;
    }
  } finally {
    currentSolveController = null;
    currentSolveId = null;
    setSolving(false);
    if (shouldResetSolverStatus) {
      setSolverStatus("求解中", "正在搜索当前石板组合的更优摆法，请稍等。");
    }
  }
}

async function stopCurrentSolve() {
  if (!currentSolveId) return;
  setSolverStatus("正在停止", "已发送中断请求，当前求解会尽快停止。");
  stopBtn.disabled = true;
  const solveId = currentSolveId;
  try {
    await fetch("/api/cancel", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ solve_id: solveId }),
    });
  } catch (error) {
    console.error("取消求解请求失败", error);
  } finally {
    if (currentSolveController) {
      currentSolveController.abort();
    }
  }
}

function clearBoard() {
  state.board = buildBoard(Math.ceil(state.slotCount / 6));
  updateEvaluation();
}

function updateSlotCount() {
  state.slotCount = clampSlotCount(slotCountInput.value);
  syncExpandBagButton();
  normalizeBoardForSlotCount();
  renderBoard();
  updateEvaluation();
}

async function init() {
  await fetchTablets();
  searchInput.addEventListener("input", renderTabletPool);
  tierFilter.addEventListener("change", renderTabletPool);
  solveBtn.addEventListener("click", solveCurrentBoard);
  stopBtn.addEventListener("click", stopCurrentSolve);
  clearBtn.addEventListener("click", clearBoard);
  slotCountInput.addEventListener("change", updateSlotCount);
  maxCellInput.addEventListener("change", updateEvaluation);
  targetFilterEnabled.addEventListener("change", syncTargetFilterState);
  addTargetRuleBtn.addEventListener("click", addTargetRule);
  cellTargetEnabled.addEventListener("change", syncTargetFilterState);
  addCellTargetBtn.addEventListener("click", addCellTarget);
  rowTargetEnabled.addEventListener("change", syncTargetFilterState);
  addRowTargetBtn.addEventListener("click", addRowTarget);
  preferCappedInput.addEventListener("change", () => enforceExclusiveToggles("capped"));
  preferGradientInput.addEventListener("change", () => enforceExclusiveToggles("gradient"));
  zoomInBtn.addEventListener("click", () => {
    boardScale += 0.1;
    applyZoom();
  });
  zoomOutBtn.addEventListener("click", () => {
    boardScale -= 0.1;
    applyZoom();
  });
  renderTabletPool();
  renderTargetRules();
  renderCellTargets();
  renderRowTargets();
  normalizeBoardForSlotCount();
  syncExpandBagButton();
  syncTargetFilterState();
  renderBoard();
  applyZoom();
  updateEvaluation();
}

init();
