// Espada pixelada (original)
filas = [
    "........###",
    ".......#..#",
    "......#..#.",
    ".....#..#..",
    ".#..#..#...",
    ".##...#....",
    "..##.#.....",
    "...##......",
    "..#.##.....",
    "##...#.....",
    "##........."];
module pixeles(lleno) for (f = [0:10], c = [0:10])
    if (lleno(f, c)) translate([c - 5.5, 4.5 - f] / 11) square(1.02 / 11);
module silueta_u() for (f = [0:10], c = [0:10]) {
    a = search("#", filas[f], 0)[0];
    if (len(a) > 0 && c >= min(a) && c <= max(a))
        translate([c - 5.5, 4.5 - f] / 11) square(1.02 / 11);
}
module tapa_u() for (f = [0:10], c = [0:10])
    if (filas[f][c] == "#") translate([c - 5.5, 4.5 - f] / 11) square(1.02 / 11);
