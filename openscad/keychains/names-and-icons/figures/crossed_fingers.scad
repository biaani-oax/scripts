// Changuitos (dedos cruzados)
module indice() capsula([-0.13, -0.08], [ 0.11, 0.40], 0.18);
module medio()  capsula([ 0.09, -0.08], [-0.09, 0.40], 0.18);
module anular()  capsula([0.17, -0.11], [0.17, 0.02], 0.15);
module menique() capsula([0.29, -0.17], [0.29, -0.06], 0.13);
module pulgar()  capsula([-0.19, -0.21], [0.13, -0.12], 0.15);
module palma() hull() {
    for (p = [[-0.16, -0.12], [0.25, -0.16], [-0.11, -0.38], [0.20, -0.38]])
        translate(p) circle(d = 0.20);
}
module silueta_u() { indice(); medio(); anular(); menique(); pulgar(); palma(); }
module tapa_u() difference() {
    silueta_u();
    borde() pulgar();
    difference() { borde() indice(); pulgar(); }
    difference() { union() { borde() anular(); borde() menique(); } pulgar(); indice(); medio(); }
}
