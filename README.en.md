# Sephiria Tablet Optimizer

[简体中文](./README.md) | **English**

Plan your *Sephiria* backpack in a browser and see how much each empty slot gains. Drag in the tablets you own, then click **自动求解** (Solve) to find a high-scoring layout that accounts for each tablet’s effects, rotations, and placement restrictions.

The tool runs locally and supports **54 tablets** and backpacks with **18–48 slots**. You can search by Chinese name or filter by rarity. Enter your tablets manually, then copy the layout into the game.

The web interface is in Chinese. This guide uses the labels you’ll see on screen so you can follow along.

## Quick start

You’ll need [Python 3.10 or later](https://www.python.org/downloads/) and a desktop browser. A mouse helps with dragging and right-clicking. The web app uses only the Python standard library, so you can skip installing packages or Node.js.

### 1. Get the project

[Download the ZIP](https://github.com/zhangfayi/sephiria-tablet-optimizer/archive/refs/heads/main.zip), extract it, and open a terminal in the folder containing `webapp.py`. On Windows, open that folder in File Explorer, type `cmd` in the address bar, and press Enter.

If you use Git, you can also clone the repository.

```bash
git clone https://github.com/zhangfayi/sephiria-tablet-optimizer.git
cd sephiria-tablet-optimizer
```

### 2. Start the local server

**Windows**

```powershell
py -3 --version
py -3 webapp.py --host 127.0.0.1 --port 18080
```

**macOS / Linux**

```bash
python3 --version
python3 webapp.py --host 127.0.0.1 --port 18080
```

### 3. Open the optimizer

Keep the terminal running and open **[http://127.0.0.1:18080/](http://127.0.0.1:18080/)**. You should see a tablet list on the left and a backpack grid on the right. Opening `webui/index.html` directly won’t load the tablet data.

Press `Ctrl+C` in the terminal to stop the server. Next time, just restart it from the project folder.

## Try two Hope tablets

1. Keep the defaults of **30 slots** and **5 points per slot**. Leave the target filter off.
2. Copy `希望` (Hope) into the search box on the left. Drag the same card to two different empty slots. Each drag adds one copy.
3. Click **自动求解** (Solve). The solver counts the tablets on the board and can change all their positions and orientations.
4. Look for **总分** (Total) above the grid. You should get **2**. Here’s one possible row with both tablets pointing at the same empty slot.

| 1 | 2 | 3 | 4 | 5 | 6 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 希望 → | **+2** | ← 希望 | · | · | · |

Click either Hope tablet to rotate it and watch where the bonus goes. Depending on your gear, you might prefer one +2 slot or two +1 slots even though the total is the same.

## Set up your backpack

| Action | How to do it |
| --- | --- |
| Resize | Set **背包格数** (Slots). Each row has six columns, and the last row can be partial. Move tablets out of slots you’ll lose before shrinking the grid. |
| Add or move | Drag a card from the list to an empty slot to add it. Drag a tablet on the grid to move it. |
| Rotate | Click a tablet to turn it 90° clockwise. Some tablets have a fixed orientation. |
| Remove | Right-click a slot to remove its tablet. Click **清空棋盘** (Clear board) to start over. |
| Cap bonuses | Set **单格上限** (Slot cap). With a cap of 5, a +7 slot contributes +5. |
| Stop a search | Click **停止求解** (Stop). The web app limits each search to three minutes. |

The page doesn’t save layouts automatically. Take a screenshot before refreshing, clearing the board, or solving again.

### Target specific bonuses

Suppose you want at least two empty slots in the interior of the backpack with +3 each.

1. Under **目标增幅筛选** (Target bonuses), check **启用筛选** (Enable). Use **删除** (Delete) to remove all but one preset rule.
2. Set **分数** (Score) to `3`, **格子数** (Slot count) to `2`, and **范围** (Area) to **内部** (Interior). Leave **固定行** (Row) and **固定列** (Column) blank.
3. Click **自动求解** (Solve) and check the empty slots. Use **添加条件** (Add rule) to target other bonuses at the same time.

The score must **match exactly** after applying the cap. With a cap of 5, a +4 slot won’t count toward a +3 target. The slot count is a minimum. Rows and columns start at **1** in the interface. Leave either field blank to allow any value.

Targets guide the search, so some may remain unmet. For small sets, the solver can skip layouts that tie on total score but meet more targets. You can adjust the result manually and watch the scores update.

### Read the scores

Use **总分** (Total) to compare layouts. It adds up the capped bonuses of empty slots, including penalties. Slots occupied by tablets contribute nothing to this total.

| Label | Meaning |
| --- | --- |
| 正向 (Positive) | Sum of positive bonuses on empty slots |
| 原始 (Raw) | Sum across all slots, including occupied ones, with the cap applied |
| 峰值 (Peak) | Highest positive bonus on an empty slot, or 0 if there are none |
| 覆盖 (Covered) | Sum of positive bonuses on slots occupied by tablets |
| UNLOCK | Number of unlock effects applied, counted separately |

## Troubleshooting

- **Python command missing?** On Windows, try replacing `py -3` with `python`. Run `python --version` to check that you have Python 3.10 or later.
- **Port already in use?** Change `18080` to `18081` in the startup command and open [http://127.0.0.1:18081/](http://127.0.0.1:18081/).
- **Page unavailable or tablet list empty?** Check that the server is still running. On the original port, the [health check](http://127.0.0.1:18080/api/health) should return `{"ok": true}`. If images are missing, make sure you extracted the entire `tablets_images_cn` folder.
- **Why can fewer tablets take longer?** With up to seven tablets, the solver searches combinations of positions and rotations. With eight or more, it builds several layouts using a greedy algorithm and improves each one locally. Results may fall short of the global optimum. You can stop a long search and continue manually.

## Optional command-line solver

Run these commands from the project folder without starting the web server. On Windows, replace `python3` with `py -3`.

```bash
python3 tablet_solver.py 希望=2
python3 tablet_solver.py --help
```

Enter each tablet as `ChineseName=quantity`, separating entries with spaces. The output includes the total score, layout, slot bonuses, and placement details. `XX` marks an occupied slot. **Command-line rows and columns start at 0.** Rotation values `0/1/2/3` mean 0°, 90°, 180°, and 270° clockwise, respectively.

## Code and references

- [Web server and API](webapp.py) · [Browser controls](webui/app.js)
- [Tablet data and rules](tablet_catalog.py) · [Scoring and solver](tablet_solver.py)
- [Illustrated Chinese–Korean tablet guide](石板中韩对照图示.md) · [Development log in Chinese](PROJECT_LOG.md)

Start the web app from `webapp.py` in the repository root. The earlier desktop version in `sephiria-inventorier-main/` is optional.
