// Piezas para dibujar figuras. No es una figura (empieza con _).
$fn = 72;
module dot(p, d) translate(p) circle(d = d);
module oval(p, w, h, a = 0) translate(p) rotate(a) scale([w / h, 1]) circle(d = h);
// trazo redondeado y curvo que pasa por todos los puntos; d es un grueso o una lista (uno por punto)
function _cr(a, b, c, d, t) = 0.5 * (2*b + (c - a)*t + (2*a - 5*b + 4*c - d)*t*t + (3*b - a - 3*c + d)*t*t*t);
module limb(pts, d) {
    n = len(pts) - 1; m = n > 1 ? 8 : 1;
    p = function (i) pts[max(0, min(n, i))];
    w = function (i) is_list(d) ? d[min(n, i)] : d;
    path = [for (i = [0:n - 1], k = [0:m - 1]) let (t = k / m)
        [_cr(p(i - 1), p(i), p(i + 1), p(i + 2), t), w(i) + (w(i + 1) - w(i)) * t], [pts[n], w(n)]];
    for (i = [0:len(path) - 2]) hull() { dot(path[i][0], path[i][1]); dot(path[i + 1][0], path[i + 1][1]); }
}
module both() { children(); mirror([1, 0]) children(); }
// redondea esquinas de afuera (o) y rincones de adentro (i)
module soft(o = 1, i = 1) offset(-i) offset(i + o) offset(-o) children();
function arc(c, r, a, b, n = 12) = [for (k = [0:n]) let (t = a + (b - a) * k / n) [c[0] + r * cos(t), c[1] + r * sin(t)]];
