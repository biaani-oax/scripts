// Palmera con sol (estilo ciudad tropical)
module sol() translate([0, -0.02]) circle(d = 0.96);
module silueta_u() sol();
module palmera() {
    trazo([[0.14, -0.50], [0.10, -0.20], [0.03, 0.12]], 0.085);                    // tronco
    for (f = [
        [[0.03, 0.12], [-0.12, 0.23], [-0.27, 0.20], [-0.36, 0.07]],
        [[0.03, 0.12], [-0.06, 0.30], [-0.20, 0.37]],
        [[0.03, 0.12], [0.14, 0.30], [0.28, 0.33]],
        [[0.03, 0.12], [0.20, 0.20], [0.33, 0.13], [0.38, 0.00]]])
        trazo(f, 0.08);                                                            // hojas
    translate([0.01, 0.11]) circle(d = 0.12);
}
module tapa_u() difference() {
    sol();
    palmera();
    for (y = [-0.25, -0.37]) translate([-0.6, y]) square([0.6, 0.045]);
}
