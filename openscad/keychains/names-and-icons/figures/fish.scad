// Pececito feliz
module cuerpo() translate([0.08, 0]) scale([1, 0.74]) circle(d = 0.80);
module cola() offset(r = 0.03) polygon([[-0.25, 0], [-0.47, 0.25], [-0.47, -0.25]]);
module silueta_u() { cuerpo(); cola(); }
module tapa_u() difference() {
    silueta_u();
    difference() { translate([0.25, 0.07]) circle(d = 0.15); translate([0.27, 0.07]) circle(d = 0.07); }  // ojo
    arco([0.34, -0.06], 0.07, 210, 330, 0.045);                                     // sonrisa
    arco([0.30, 0.0], 0.26, 145, 215, 0.045);                                       // agalla
    for (y = [-0.12, 0.12]) capsula([-0.40, y * 1.2], [-0.30, y * 0.4], 0.04);     // cola
}
