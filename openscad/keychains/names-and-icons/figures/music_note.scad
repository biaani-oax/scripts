// Notas musicales
module cabeza(x, y) translate([x, y]) rotate(20) scale([1, 0.78]) circle(d = 0.36);
module silueta_u() {
    cabeza(-0.27, -0.33); cabeza(0.29, -0.22);
    translate([-0.19, -0.33]) square([0.09, 0.66]);
    translate([0.37, -0.22]) square([0.09, 0.66]);
    polygon([[-0.19, 0.22], [0.46, 0.35], [0.46, 0.49], [-0.19, 0.36]]);
}
module tapa_u() silueta_u();
