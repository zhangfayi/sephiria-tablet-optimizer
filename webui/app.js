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
const countsPanel = document.getElementById("countsPanel");
const placementsPanel = document.getElementById("placementsPanel");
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
const tabletCardTemplate = document.getElementById("tabletCardTemplate");

let boardScale = 1;
let currentSolveController = null;
let currentSolveId = null;

function clampSlotCount(value) {
  const parsed = Number.parseInt(value, 10);
  if (!Number.isFinite(parsed)) return 30;
  return Math.max(18, Math.min(48, parsed));
}

function getMaxCellLimit() {
  const parsed = Number.parseInt(maxCellInput.value, 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 7;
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

function renderCounts() {
  const counts = countPlacedItems();
  countsPanel.innerHTML = "";
  const names = Object.keys(counts).sort();
  if (!names.length) {
    countsPanel.innerHTML = '<div class="count-row"><span>暂无石板</span><span>0</span></div>';
    return;
  }
  names.forEach((name) => {
    const row = document.createElement("div");
    row.className = "count-row";
    row.innerHTML = `<span>${name}</span><strong>${counts[name]}</strong>`;
    countsPanel.appendChild(row);
  });
}

function renderPlacements(placements) {
  placementsPanel.innerHTML = "";
  if (!placements.length) {
    placementsPanel.innerHTML = '<div class="placement-row"><span>还没有摆放石板</span></div>';
    return;
  }
  placements
    .slice()
    .sort((a, b) => a.row - b.row || a.col - b.col)
    .forEach((placement) => {
      const row = document.createElement("div");
      row.className = "placement-row";
      row.innerHTML = `<span>${placement.name}</span><span>(${placement.row}, ${placement.col}) · R${placement.rotation}</span>`;
      placementsPanel.appendChild(row);
    });
}

async function updateEvaluation() {
  renderCounts();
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
  renderPlacements(data.placements);
}

async function solveCurrentBoard() {
  const counts = countPlacedItems();
  currentSolveController = new AbortController();
  currentSolveId = `${Date.now()}-${Math.random().toString(16).slice(2)}`;
  setSolverStatus("求解中", "正在搜索当前石板组合的更优摆法，请稍等。");
  setSolving(true);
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
      }),
    });
    const data = await response.json();
    if (data.cancelled) {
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
    setSolverStatus("求解中", "正在搜索当前石板组合的更优摆法，请稍等。");
    setSolving(false);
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
  normalizeBoardForSlotCount();
  syncExpandBagButton();
  renderBoard();
  applyZoom();
  updateEvaluation();
}

init();
