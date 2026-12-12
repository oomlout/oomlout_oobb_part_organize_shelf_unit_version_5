// X right, Y up, Z towards back. Dimensions in millimetres.
color("#DBB581") translate([0,0.0,0]) cube([360,12,120]);
color("#DBB581") translate([12.0,84.0,0]) cube([102.0,12,120]);
color("#DBB581") translate([126.0,84.0,0]) cube([108,12,120]);
color("#DBB581") translate([246.0,84.0,0]) cube([102.0,12,120]);
color("#DBB581") translate([0,168.0,0]) cube([360,12,120]);
color("#DBB581") translate([0.0,12,0]) cube([12,156,120]);
color("#DBB581") translate([114.0,12,0]) cube([12,156,120]);
color("#DBB581") translate([234.0,12,0]) cube([12,156,120]);
color("#DBB581") translate([348.0,12,0]) cube([12,156,120]);
color("#00B1B7") translate([6.0,6.0,-4]) rotate([0,0,0])
union() {
linear_extrude(4)
difference() {
  polygon([[22.6, 7.6], [22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, 6.1], [6.1, 6.1], [6.1, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, -6.1], [22.6, -6.1]]);
}

color("#00B1B7") translate([120,6.0,-4]) rotate([0,0,0])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([240,6.0,-4]) rotate([0,0,0])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([354.0,6.0,-4]) rotate([0,0,90])
union() {
linear_extrude(4)
difference() {
  polygon([[22.6, 7.6], [22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, 6.1], [6.1, 6.1], [6.1, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, -6.1], [22.6, -6.1]]);
}

color("#00B1B7") translate([6.0,90,-4]) rotate([0,0,270])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([120,90,-4]) rotate([0,0,0])
union() {
linear_extrude(4)
difference() {
  polygon([[-7.6, -22.6], [-7.6, -7.6], [-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6], [7.6, -7.6], [7.6, -22.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
  translate([0,-15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-7.6, -7.6], [-22.6, -7.6], [-22.6, -6.1], [-6.1, -6.1], [-6.1, -22.6], [-7.6, -22.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [7.6, -7.6], [7.6, -22.6], [6.1, -22.6], [6.1, -6.1], [22.6, -6.1]]);
}

color("#00B1B7") translate([240,90,-4]) rotate([0,0,0])
union() {
linear_extrude(4)
difference() {
  polygon([[-7.6, -22.6], [-7.6, -7.6], [-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6], [7.6, -7.6], [7.6, -22.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
  translate([0,-15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-7.6, -7.6], [-22.6, -7.6], [-22.6, -6.1], [-6.1, -6.1], [-6.1, -22.6], [-7.6, -22.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [7.6, -7.6], [7.6, -22.6], [6.1, -22.6], [6.1, -6.1], [22.6, -6.1]]);
}

color("#00B1B7") translate([354.0,90,-4]) rotate([0,0,90])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([6.0,174.0,-4]) rotate([0,0,270])
union() {
linear_extrude(4)
difference() {
  polygon([[22.6, 7.6], [22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, 6.1], [6.1, 6.1], [6.1, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, -6.1], [22.6, -6.1]]);
}

color("#00B1B7") translate([120,174.0,-4]) rotate([0,0,180])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([240,174.0,-4]) rotate([0,0,180])
union() {
linear_extrude(4)
difference() {
  polygon([[-22.6, -7.6], [-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, -7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
  translate([-15,0]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, -6.1], [22.6, -6.1], [22.6, -7.6], [-22.6, -7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[-22.6, 7.6], [-7.6, 7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, 6.1], [-22.6, 6.1]]);
  translate([0,0,4]) linear_extrude(15) polygon([[7.6, 22.6], [7.6, 7.6], [22.6, 7.6], [22.6, 6.1], [6.1, 6.1], [6.1, 22.6]]);
}

color("#00B1B7") translate([354.0,174.0,-4]) rotate([0,0,180])
union() {
linear_extrude(4)
difference() {
  polygon([[22.6, 7.6], [22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [7.6, 22.6], [7.6, 7.6]]);
  translate([15,0]) circle(r=3.3, $fn=96);
  translate([0,15]) circle(r=3.3, $fn=96);
}
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, 6.1], [6.1, 6.1], [6.1, 22.6], [7.6, 22.6], [7.6, 7.6], [22.6, 7.6]]);
  translate([0,0,4]) linear_extrude(15) polygon([[22.6, -7.6], [-7.6, -7.6], [-7.6, 22.6], [-6.1, 22.6], [-6.1, -6.1], [22.6, -6.1]]);
}

