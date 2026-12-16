// Casco de futbol americano (vista de lado, mirando a la derecha)
module casco() difference() {
    translate([-0.05, 0.05]) circle(r = 0.43);
    polygon([[0.13, 0.00], [0.6, 0.00], [0.6, -0.6], [0.04, -0.6]]);     // abertura de la cara
}
module mascara() {
    trazo([[0.40, 0.02], [0.45, -0.17], [0.40, -0.37]], 0.075);           // barra del frente
    for (b = [[0.13, -0.06, 0.42, -0.06], [0.10, -0.21, 0.45, -0.21], [0.06, -0.36, 0.40, -0.36]])
        capsula([b[0], b[1]], [b[2], b[3]], 0.075);
}
module silueta_u() { casco(); mascara(); }
module tapa_u() difference() {
    silueta_u();
    arco([-0.05, 0.05], 0.31, 35, 190, 0.065);                          // franja
    translate([-0.02, -0.12]) circle(d = 0.13);                           // oreja
}
