// Rock (cuernitos)
module indice()  capsula([-0.17, -0.10], [-0.23, 0.41], 0.17);
module menique() capsula([ 0.24, -0.12], [ 0.31, 0.32], 0.15);
module medio()   capsula([-0.02, -0.08], [-0.02, 0.07], 0.16);
module anular()  capsula([ 0.13, -0.09], [ 0.13, 0.04], 0.15);
module pulgar()  capsula([-0.24, -0.23], [ 0.10, -0.13], 0.16);
module palma() hull() {
    for (p = [[-0.17, -0.14], [0.23, -0.17], [-0.11, -0.38], [0.18, -0.38]])
        translate(p) circle(d = 0.21);
}
module silueta_u() { indice(); menique(); medio(); anular(); pulgar(); palma(); }
module tapa_u() difference() {
    silueta_u();
    borde() pulgar();
    difference() { union() { borde() medio(); borde() anular(); } pulgar(); }
}
