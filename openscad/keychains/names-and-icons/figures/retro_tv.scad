// Tele retro con botón de play (videos)
module cuerpo() translate([-0.38, -0.33]) offset(r = 0.10) square([0.76, 0.52]);
module silueta_u() {
    cuerpo();
    for (s = [-1, 1]) scale([s, 1]) {
        capsula([0.04, 0.27], [0.27, 0.46], 0.07);
        capsula([0.24, -0.42], [0.30, -0.46], 0.08);
    }
}
module tapa_u() difference() {
    silueta_u();
    offset(r = 0.03) polygon([[-0.11, 0.07], [-0.11, -0.23], [0.16, -0.08]]);
}
