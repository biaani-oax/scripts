// Balón de futbol americano (oval con costuras)
module silueta_u() scale([1, 0.58]) circle(d = 1);
module tapa_u() difference() {
    silueta_u();
    // línea central de la costura
    capsula([-0.30, 0], [0.30, 0], 0.05);
    // cruces de los cordones
    for (x = [-0.20, -0.10, 0, 0.10, 0.20]) capsula([x, -0.12], [x, 0.12], 0.05);
    // franjas de las puntas
    for (s = [-1, 1]) scale([s, 1]) translate([0.40, 0]) scale([1, 1.4]) capsula([0, -0.14], [0, 0.14], 0.05);
}
