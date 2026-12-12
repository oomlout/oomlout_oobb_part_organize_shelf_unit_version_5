difference() {
  polygon([[0.0, 0.0], [0.0, 255.0], [600.0, 255.0], [600.0, 0.0]]);
  translate([240,45]) circle(r=3.3, $fn=96);
  translate([240,210]) circle(r=3.3, $fn=96);
}
