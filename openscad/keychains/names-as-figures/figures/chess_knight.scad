// Caballo
include <_shapes.scad>
module drawing() {
    soft(0.7, 1) {
        polygon(concat([[-14, -13], [-11, -5], [-3, 3], [-11, 1.5], [-17, 0.5], [-19.5, 5], [-17, 10], [-10, 17], [-6, 21], [-4.5, 27], [0, 22.5]],
            arc([0, 4], 18.5, 78, 0), [[17.5, -6], [15, -13]]));
        hull() both() dot([16, -13], 5);
        hull() both() dot([18, -19.5], 9);
    }
}
module figure() scale(0.9140) translate([-0.00, -1.16]) drawing();   // lado largo de 46 mm, centrada
function ring_at() = [4.6, 17.9, 80];   // argolla: x, y, hacia donde sale
figure();
