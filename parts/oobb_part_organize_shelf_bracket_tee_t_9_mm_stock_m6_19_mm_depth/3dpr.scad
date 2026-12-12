union() {
linear_extrude(4)
difference() {
  polygon([[-21.1, -6.1], [-21.1, 6.1], [-6.1, 6.1], [-6.1, 21.1], [6.1, 21.1], [6.1, 6.1], [21.1, 6.1], [21.1, -6.1]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-21.1, -4.6], [21.1, -4.6], [21.1, -6.1], [-21.1, -6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-21.1, 6.1], [-6.1, 6.1], [-6.1, 21.1], [-4.6, 21.1], [-4.6, 4.6], [-21.1, 4.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[6.1, 21.1], [6.1, 6.1], [21.1, 6.1], [21.1, 4.6], [4.6, 4.6], [4.6, 21.1]]);
}
