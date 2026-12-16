// Amor y paz
module indice()  capsula([-0.07, -0.05], [-0.23, 0.40], 0.18);
module medio()   capsula([ 0.07, -0.05], [ 0.11, 0.41], 0.18);
module anular()  capsula([ 0.17, -0.12], [ 0.17, 0.04], 0.15);
module menique() capsula([ 0.29, -0.17], [ 0.29, -0.04], 0.13);
module pulgar()  capsula([-0.18, -0.20], [ 0.13, -0.11], 0.15);
module palma() hull() {
    for (p = [[-0.16, -0.10], [0.25, -0.15], [-0.11, -0.38], [0.20, -0.38]])
        translate(p) circle(d = 0.20);
}
module silueta_u() { indice(); medio(); anular(); menique(); pulgar(); palma(); }
module tapa_u() difference() {
    silueta_u();
    borde() pulgar();
    difference() { union() { borde() anular(); borde() menique(); } pulgar(); }
    difference() { borde() medio(); indice(); anular(); pulgar(); palma(); }
}
