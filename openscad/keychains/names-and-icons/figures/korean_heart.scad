// Corazón coreano (solo la mano)
module pulgar() capsula([-0.19, -0.13], [ 0.18, 0.34], 0.21);
module indice() capsula([ 0.06, -0.10], [-0.18, 0.39], 0.19);
module dedos() for (i = [0:2])
    capsula([0.00, -0.11 - 0.14 * i], [0.27 - 0.03 * i, -0.11 - 0.14 * i], 0.16);
module puno() hull() {
    for (p = [[-0.17, -0.17], [0.05, -0.12], [-0.13, -0.37], [0.05, -0.38]])
        translate(p) circle(d = 0.22);
}
module silueta_u() { pulgar(); indice(); puno(); dedos(); }
module tapa_u() difference() {
    silueta_u();
    borde(0.05) pulgar();
    difference() { borde(0.05) indice(); pulgar(); }
    for (y = [-0.18, -0.32]) capsula([0.07, y], [0.5, y], 0.045);
}
