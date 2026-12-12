// X right, Y up, Z towards back. Dimensions in millimetres.
color("#DBB581") translate([0,0.0,0]) cube([1218.5,12,360]);
color("#DBB581") translate([12.0,609.0,0]) cube([492.0,12,360]);
color("#DBB581") translate([516.0,609.0,0]) cube([690.5,12,360]);
color("#DBB581") translate([0,1230.5,0]) cube([1218.5,12,360]);
color("#DBB581") translate([0.0,12,0]) cube([12,1218.5,360]);
color("#DBB581") translate([504.0,12,0]) cube([12,1218.5,360]);
color("#DBB581") translate([1206.5,12,0]) cube([12,1218.5,360]);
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

color("#00B1B7") translate([510,6.0,-4]) rotate([0,0,0])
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

color("#00B1B7") translate([1212.5,6.0,-4]) rotate([0,0,90])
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

color("#00B1B7") translate([6.0,615,-4]) rotate([0,0,270])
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

color("#00B1B7") translate([510,615,-4]) rotate([0,0,0])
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

color("#00B1B7") translate([1212.5,615,-4]) rotate([0,0,90])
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

color("#00B1B7") translate([6.0,1236.5,-4]) rotate([0,0,270])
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

color("#00B1B7") translate([510,1236.5,-4]) rotate([0,0,180])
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

color("#00B1B7") translate([1212.5,1236.5,-4]) rotate([0,0,180])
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

