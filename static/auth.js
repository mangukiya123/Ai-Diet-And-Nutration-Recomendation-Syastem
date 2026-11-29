/* =========================================
      AI Diet Authentication JavaScript
========================================= */

/* -------------------------------
   Page Loading Animation
-------------------------------- */

window.addEventListener("load", function(){

    document.body.classList.add("loaded");

});


/* -------------------------------
   Show / Hide Password
-------------------------------- */

const passwordInput = document.getElementById("password");

const togglePassword = document.getElementById("togglePassword");

if(togglePassword){

togglePassword.addEventListener("click",function(){

    if(passwordInput.type==="password"){

        passwordInput.type="text";

        this.classList.remove("fa-eye");

        this.classList.add("fa-eye-slash");

    }

    else{

        passwordInput.type="password";

        this.classList.remove("fa-eye-slash");

        this.classList.add("fa-eye");

    }

});

}


/* -------------------------------
   Input Animation
-------------------------------- */

const inputs=document.querySelectorAll(".input-box input");

inputs.forEach(input=>{

input.addEventListener("focus",()=>{

input.parentElement.style.transform="scale(1.02)";

});

input.addEventListener("blur",()=>{

input.parentElement.style.transform="scale(1)";

});

});


/* -------------------------------
   Login Button Animation
-------------------------------- */

const loginBtn=document.querySelector(".login-btn");

if(loginBtn){

loginBtn.addEventListener("click",function(){

this.innerHTML="<i class='fa-solid fa-spinner fa-spin'></i> Logging In...";

});

}


/* -------------------------------
   Floating Cards Hover
-------------------------------- */

const cards=document.querySelectorAll(".floating-card");

cards.forEach(card=>{

card.addEventListener("mouseenter",()=>{

card.style.transform="translateY(-12px) scale(1.05)";

});

card.addEventListener("mouseleave",()=>{

card.style.transform="translateY(0px) scale(1)";

});

});


/* -------------------------------
   Mouse Glow
-------------------------------- */

const glow=document.createElement("div");

glow.className="mouse-glow";

document.body.appendChild(glow);

document.addEventListener("mousemove",(e)=>{

glow.style.left=e.pageX+"px";

glow.style.top=e.pageY+"px";

});


/* -------------------------------
   Floating Background Icons
-------------------------------- */

const icons=["🍎","🥗","💚","🥦","🍇","🥕"];

function createFloatingIcon(){

const icon=document.createElement("div");

icon.className="floating-emoji";

icon.innerHTML=icons[Math.floor(Math.random()*icons.length)];

icon.style.left=Math.random()*100+"vw";

icon.style.animationDuration=6+Math.random()*6+"s";

icon.style.fontSize=(20+Math.random()*25)+"px";

document.body.appendChild(icon);

setTimeout(()=>{

icon.remove();

},12000);

}

setInterval(createFloatingIcon,1800);


/* -------------------------------
   Role Selection Animation
-------------------------------- */

const roles=document.querySelectorAll(".role-box label");

roles.forEach(role=>{

role.addEventListener("click",()=>{

roles.forEach(r=>{

r.style.background="white";

r.style.color="#111";

});

role.style.background="#16a34a";

role.style.color="white";

});

});


/* -------------------------------
   Login Card Animation
-------------------------------- */

const loginCard=document.querySelector(".login-card");

document.addEventListener("mousemove",(e)=>{

let x=(window.innerWidth/2-e.pageX)/45;

let y=(window.innerHeight/2-e.pageY)/45;

loginCard.style.transform="rotateY("+x+"deg) rotateX("+(-y)+"deg)";

});

document.addEventListener("mouseleave",()=>{

loginCard.style.transform="rotateY(0deg) rotateX(0deg)";

});

/* ==========================
      User/Admin Toggle
========================== */

const userRole = document.getElementById("userRole");
const adminRole = document.getElementById("adminRole");

const registerSection = document.getElementById("registerSection");

const loginTitle = document.getElementById("loginTitle");
const loginSubtitle = document.getElementById("loginSubtitle");

function updateRoleUI(){

    if(userRole.checked){

        loginTitle.innerHTML="Welcome Back!";

        loginSubtitle.innerHTML="Login to continue your healthy journey";

        registerSection.style.display="block";

    }

    else{

        loginTitle.innerHTML="Administrator Login";

        loginSubtitle.innerHTML="Authorized personnel only";

        registerSection.style.display="none";

    }

}

userRole.addEventListener("change",updateRoleUI);

adminRole.addEventListener("change",updateRoleUI);
const loginIcon = document.getElementById("loginIcon");

if(userRole.checked){

    loginIcon.className="fa-solid fa-user";

}
else{

    loginIcon.className="fa-solid fa-user-shield";

}

updateRoleUI();