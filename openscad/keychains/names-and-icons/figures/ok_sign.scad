// Rico / perfecto (OK)
module aro() translate([-0.20, 0.02]) difference() { circle(d = 0.54); circle(d = 0.22); }
module dedos() {
    capsula([0.00, -0.06], [0.06, 0.42], 0.15);
    capsula([0.07, -0.10], [0.25, 0.35], 0.15);
    capsula([0.12, -0.15], [0.40, 0.19], 0.14);
}
module palma() hull() {
    for (p = [[-0.14, -0.20], [0.14, -0.14], [-0.04, -0.38], [0.16, -0.38]])
        translate(p) circle(d = 0.21);
}
module silueta_u() { aro(); dedos(); palma(); }
module tapa_u() difference() {
    silueta_u();
    difference() { borde(0.045) hull() aro(); hull() aro(); }
    capsula([0.07, 0.05], [0.16, 0.42], 0.04);
    capsula([0.14, -0.02], [0.37, 0.33], 0.04);
}
