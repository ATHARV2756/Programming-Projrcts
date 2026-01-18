import javax.swing.*;
import javax.swing.Timer;
import java.awt.*;
import java.awt.event.*;
import java.util.*;

// ==================== Move Command Class ====================
/**
 * Represents a single move in the Sudoku game.
 * Implements Command Pattern for undo/redo functionality.
 */
class Move {
    private final int row;
    private final int col;
    private final int oldValue;
    private final int newValue;

    public Move(int row, int col, int oldValue, int newValue) {
        this.row = row;
        this.col = col;
        this.oldValue = oldValue;
        this.newValue = newValue;
    }

    public int getRow() { return row; }
    public int getCol() { return col; }
    public int getOldValue() { return oldValue; }
    public int getNewValue() { return newValue; }
}

// ==================== Undo/Redo Manager ====================
/**
 * Manages undo and redo operations using two stacks.
 */
class UndoRedoManager {
    private final Stack<Move> undoStack;
    private final Stack<Move> redoStack;

    public UndoRedoManager() {
        undoStack = new Stack<>();
        redoStack = new Stack<>();
    }

    public void addMove(Move move) {
        undoStack.push(move);
        redoStack.clear(); // Clear redo stack on new move
    }

    public Move undo() {
        if (undoStack.isEmpty()) return null;
        Move move = undoStack.pop();
        redoStack.push(move);
        return move;
    }

    public Move redo() {
        if (redoStack.isEmpty()) return null;
        Move move = redoStack.pop();
        undoStack.push(move);
        return move;
    }

    public boolean canUndo() { return !undoStack.isEmpty(); }
    public boolean canRedo() { return !redoStack.isEmpty(); }
    public void clear() { undoStack.clear(); redoStack.clear(); }
}

// ==================== Sudoku Board ====================
/**
 * Core Sudoku board logic with validation.
 */
class SudokuBoard {
    private int[][] grid;
    private boolean[][] fixed; // Tracks original puzzle cells

    public SudokuBoard() {
        grid = new int[9][9];
        fixed = new boolean[9][9];
    }

    public void setCell(int row, int col, int value) {
        if (row >= 0 && row < 9 && col >= 0 && col < 9) {
            grid[row][col] = value;
        }
    }

    public int getCell(int row, int col) {
        return grid[row][col];
    }

    public boolean isFixed(int row, int col) {
        return fixed[row][col];
    }

    public void setFixed(int row, int col, boolean isFixed) {
        fixed[row][col] = isFixed;
    }

    /**
     * Validates if a number can be placed at a given position.
     */
    public boolean isValidMove(int row, int col, int num) {
        if (num == 0) return true; // Allow clearing

        // Check row
        for (int c = 0; c < 9; c++) {
            if (c != col && grid[row][c] == num) return false;
        }

        // Check column
        for (int r = 0; r < 9; r++) {
            if (r != row && grid[r][col] == num) return false;
        }

        // Check 3x3 box
        int boxRow = (row / 3) * 3;
        int boxCol = (col / 3) * 3;
        for (int r = boxRow; r < boxRow + 3; r++) {
            for (int c = boxCol; c < boxCol + 3; c++) {
                if ((r != row || c != col) && grid[r][c] == num) return false;
            }
        }

        return true;
    }

    /**
     * Checks if the board is completely and correctly filled.
     */
    public boolean isSolved() {
        for (int r = 0; r < 9; r++) {
            for (int c = 0; c < 9; c++) {
                if (grid[r][c] == 0) return false;
                int temp = grid[r][c];
                grid[r][c] = 0;
                if (!isValidMove(r, c, temp)) {
                    grid[r][c] = temp;
                    return false;
                }
                grid[r][c] = temp;
            }
        }
        return true;
    }

    public void copyFrom(int[][] source) {
        for (int i = 0; i < 9; i++) {
            System.arraycopy(source[i], 0, grid[i], 0, 9);
        }
    }

    public int[][] getGrid() { return grid; }
}

// ==================== Sudoku Generator ====================
/**
 * Generates valid Sudoku puzzles with adjustable difficulty.
 */
class SudokuGenerator {
    private Random random = new Random();

    public int[][] generate(String difficulty) {
        int[][] board = new int[9][9];
        fillBoard(board);

        // Remove cells based on difficulty
        int cellsToRemove;
        switch (difficulty.toLowerCase()) {
            case "easy": cellsToRemove = 35; break;
            case "medium": cellsToRemove = 45; break;
            case "hard": cellsToRemove = 55; break;
            default: cellsToRemove = 40;
        }

        removeCells(board, cellsToRemove);
        return board;
    }

    private boolean fillBoard(int[][] board) {
        for (int row = 0; row < 9; row++) {
            for (int col = 0; col < 9; col++) {
                if (board[row][col] == 0) {
                    ArrayList<Integer> nums = new ArrayList<>();
                    for (int i = 1; i <= 9; i++) nums.add(i);
                    Collections.shuffle(nums);

                    for (int num : nums) {
                        if (isValid(board, row, col, num)) {
                            board[row][col] = num;
                            if (fillBoard(board)) return true;
                            board[row][col] = 0;
                        }
                    }
                    return false;
                }
            }
        }
        return true;
    }

    private boolean isValid(int[][] board, int row, int col, int num) {
        for (int i = 0; i < 9; i++) {
            if (board[row][i] == num || board[i][col] == num) return false;
        }
        int boxRow = (row / 3) * 3;
        int boxCol = (col / 3) * 3;
        for (int r = boxRow; r < boxRow + 3; r++) {
            for (int c = boxCol; c < boxCol + 3; c++) {
                if (board[r][c] == num) return false;
            }
        }
        return true;
    }

    private void removeCells(int[][] board, int count) {
        while (count > 0) {
            int row = random.nextInt(9);
            int col = random.nextInt(9);
            if (board[row][col] != 0) {
                board[row][col] = 0;
                count--;
            }
        }
    }
}

// ==================== Custom Cell TextField ====================
class CellTextField extends JTextField {
    private final int row, col;
    private boolean isFixed;

    public CellTextField(int row, int col) {
        super();
        this.row = row;
        this.col = col;
        setHorizontalAlignment(JTextField.CENTER);
        setFont(new Font("Arial", Font.BOLD, 20));
    }

    public int getRowIndex() { return row; }
    public int getColIndex() { return col; }

    public void setFixedCell(boolean fixed) {
        this.isFixed = fixed;
        setEditable(!fixed);
        if (fixed) {
            setBackground(new Color(220, 220, 220));
            setForeground(Color.BLACK);
        } else {
            setBackground(Color.WHITE);
            setForeground(Color.BLUE);
        }
    }

    public boolean isFixedCell() { return isFixed; }
}

// ==================== Main Sudoku GUI ====================
class SudokuGame extends JFrame {
    private SudokuBoard board;
    private UndoRedoManager undoRedoManager;
    private SudokuGenerator generator;
    private CellTextField[][] cells;

    private JButton undoBtn, redoBtn, resetBtn, newGameBtn;
    private JLabel statusLabel, timerLabel, mistakeLabel;
    private Timer timer;
    private int seconds = 0;
    private int mistakes = 0;

    public SudokuGame() {
        board = new SudokuBoard();
        undoRedoManager = new UndoRedoManager();
        generator = new SudokuGenerator();
        cells = new CellTextField[9][9];

        initUI();
        startNewGame("medium");
    }

    private void initUI() {
        setTitle("Sudoku Game with Undo/Redo");
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setLayout(new BorderLayout(10, 10));

        // Create grid panel
        JPanel gridPanel = new JPanel(new GridLayout(9, 9, 1, 1));
        gridPanel.setBackground(Color.BLACK);
        gridPanel.setBorder(BorderFactory.createEmptyBorder(10, 10, 10, 10));

        for (int r = 0; r < 9; r++) {
            for (int c = 0; c < 9; c++) {
                CellTextField cell = new CellTextField(r, c);
                cells[r][c] = cell;

                // Add thicker borders for 3x3 boxes
                int top = (r % 3 == 0) ? 2 : 0;
                int left = (c % 3 == 0) ? 2 : 0;
                cell.setBorder(BorderFactory.createMatteBorder(top, left, 1, 1, Color.BLACK));

                cell.addKeyListener(new KeyAdapter() {
                    @Override
                    public void keyTyped(KeyEvent e) {
                        handleCellInput(cell, e);
                    }
                });

                gridPanel.add(cell);
            }
        }

        // Control panel
        JPanel controlPanel = new JPanel(new FlowLayout());
        undoBtn = new JButton("Undo");
        redoBtn = new JButton("Redo");
        resetBtn = new JButton("Reset");
        newGameBtn = new JButton("New Game");

        undoBtn.addActionListener(e -> performUndo());
        redoBtn.addActionListener(e -> performRedo());
        resetBtn.addActionListener(e -> resetBoard());
        newGameBtn.addActionListener(e -> showNewGameDialog());

        controlPanel.add(undoBtn);
        controlPanel.add(redoBtn);
        controlPanel.add(resetBtn);
        controlPanel.add(newGameBtn);

        // Status panel
        JPanel statusPanel = new JPanel(new GridLayout(3, 1));
        timerLabel = new JLabel("Time: 00:00", SwingConstants.CENTER);
        mistakeLabel = new JLabel("Mistakes: 0", SwingConstants.CENTER);
        statusLabel = new JLabel("Ready to play!", SwingConstants.CENTER);

        statusPanel.add(timerLabel);
        statusPanel.add(mistakeLabel);
        statusPanel.add(statusLabel);

        add(gridPanel, BorderLayout.CENTER);
        add(controlPanel, BorderLayout.NORTH);
        add(statusPanel, BorderLayout.SOUTH);

        // Timer
        timer = new Timer(1000, e -> {
            seconds++;
            int mins = seconds / 60;
            int secs = seconds % 60;
            timerLabel.setText(String.format("Time: %02d:%02d", mins, secs));
        });

        setSize(600, 650);
        setLocationRelativeTo(null);
        updateButtons();
    }

    private void handleCellInput(CellTextField cell, KeyEvent e) {
        if (cell.isFixedCell()) {
            e.consume();
            return;
        }

        char c = e.getKeyChar();

        // Allow only digits 1-9 or backspace/delete
        if (c >= '1' && c <= '9') {
            int num = c - '0';
            int row = cell.getRowIndex();
            int col = cell.getColIndex();

            if (board.isValidMove(row, col, num)) {
                int oldValue = board.getCell(row, col);
                Move move = new Move(row, col, oldValue, num);
                undoRedoManager.addMove(move);
                board.setCell(row, col, num);
                cell.setForeground(Color.BLUE);
                cell.setText(String.valueOf(num));

                if (board.isSolved()) {
                    timer.stop();
                    statusLabel.setText("Congratulations! You solved it!");
                    SwingUtilities.invokeLater(() -> {
                        JOptionPane.showMessageDialog(this,
                                "Puzzle solved in " + formatTime(seconds) + "!",
                                "Victory!", JOptionPane.INFORMATION_MESSAGE);
                    });
                }
            } else {
                mistakes++;
                mistakeLabel.setText("Mistakes: " + mistakes);
                cell.setForeground(Color.RED);
                cell.setText(String.valueOf(num));
                Timer flashTimer = new Timer(500, evt -> {
                    cell.setText("");
                    cell.setForeground(Color.BLUE);
                });
                flashTimer.setRepeats(false);
                flashTimer.start();
            }
            e.consume();
            updateButtons();
        } else if (c == KeyEvent.VK_BACK_SPACE || c == KeyEvent.VK_DELETE || c == '0') {
            int row = cell.getRowIndex();
            int col = cell.getColIndex();
            int oldValue = board.getCell(row, col);

            if (oldValue != 0) {
                Move move = new Move(row, col, oldValue, 0);
                undoRedoManager.addMove(move);
                board.setCell(row, col, 0);
                cell.setText("");
                updateButtons();
            }
            e.consume();
        } else if (!Character.isISOControl(c)) {
            e.consume();
        }
    }

    private void performUndo() {
        Move move = undoRedoManager.undo();
        if (move != null) {
            board.setCell(move.getRow(), move.getCol(), move.getOldValue());
            CellTextField cell = cells[move.getRow()][move.getCol()];
            cell.setText(move.getOldValue() == 0 ? "" : String.valueOf(move.getOldValue()));
            cell.setForeground(Color.BLUE);
            statusLabel.setText("Undo performed");
            updateButtons();
        }
    }

    private void performRedo() {
        Move move = undoRedoManager.redo();
        if (move != null) {
            board.setCell(move.getRow(), move.getCol(), move.getNewValue());
            CellTextField cell = cells[move.getRow()][move.getCol()];
            cell.setText(move.getNewValue() == 0 ? "" : String.valueOf(move.getNewValue()));
            cell.setForeground(Color.BLUE);
            statusLabel.setText("Redo performed");
            updateButtons();
        }
    }

    private void resetBoard() {
        undoRedoManager.clear();
        for (int r = 0; r < 9; r++) {
            for (int c = 0; c < 9; c++) {
                if (!board.isFixed(r, c)) {
                    board.setCell(r, c, 0);
                    cells[r][c].setText("");
                }
            }
        }
        seconds = 0;
        mistakes = 0;
        mistakeLabel.setText("Mistakes: 0");
        statusLabel.setText("Board reset");
        updateButtons();
    }

    private void startNewGame(String difficulty) {
        int[][] puzzle = generator.generate(difficulty);
        board.copyFrom(puzzle);

        for (int r = 0; r < 9; r++) {
            for (int c = 0; c < 9; c++) {
                int val = board.getCell(r, c);
                boolean fixed = val != 0;
                board.setFixed(r, c, fixed);
                cells[r][c].setFixedCell(fixed);
                cells[r][c].setText(val == 0 ? "" : String.valueOf(val));
            }
        }

        undoRedoManager.clear();
        seconds = 0;
        mistakes = 0;
        mistakeLabel.setText("Mistakes: 0");
        statusLabel.setText("New game started - " + difficulty);
        timer.restart();
        updateButtons();
    }

    private void showNewGameDialog() {
        String[] options = {"Easy", "Medium", "Hard"};
        int choice = JOptionPane.showOptionDialog(this,
                "Select difficulty level:",
                "New Game",
                JOptionPane.DEFAULT_OPTION,
                JOptionPane.QUESTION_MESSAGE,
                null, options, options[1]);

        if (choice >= 0) {
            startNewGame(options[choice].toLowerCase());
        }
    }

    private void updateButtons() {
        undoBtn.setEnabled(undoRedoManager.canUndo());
        redoBtn.setEnabled(undoRedoManager.canRedo());
    }

    private String formatTime(int sec) {
        return String.format("%02d:%02d", sec / 60, sec % 60);
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            new SudokuGame().setVisible(true);
        });
    }
}